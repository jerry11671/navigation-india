import asyncio
import random
import time
from typing import Any, Mapping, Optional

import httpx
import orjson
from tenacity import AsyncRetrying, retry_if_exception_type, retry_if_result, stop_after_attempt, wait_exponential

from shared.logger import logger


class HttpClientSingleton:
    _client: Optional[httpx.AsyncClient] = None
    _lock: asyncio.Lock = asyncio.Lock()
    created_at: Optional[float] = None

    @classmethod
    async def _close_and_discard(
        cls,
        *,
        expected_client: Optional[httpx.AsyncClient] = None,
    ) -> None:
        async with cls._lock:
            client = cls._client
            if client is None:
                cls.created_at = None
                return

            if expected_client is not None and client is not expected_client:
                return

            try:
                await client.aclose()
            except Exception:
                pass

            if cls._client is client:
                cls._client = None
                cls.created_at = None

    @classmethod
    async def get_client(cls) -> httpx.AsyncClient:
        async with cls._lock:
            now = time.monotonic()
            client = cls._client

            if client is not None:
                if cls.created_at is None:
                    cls.created_at = now
                elif (now - cls.created_at) > 1800:
                    try:
                        await client.aclose()
                    except Exception:
                        pass
                    cls._client = None
                    cls.created_at = None
                    client = None

            if client is None:
                limits = httpx.Limits(max_connections=500, max_keepalive_connections=50)
                timeout = httpx.Timeout(10.0)
                client = httpx.AsyncClient(
                    limits=limits,
                    timeout=timeout,
                    http2=True,
                )
                cls._client = client
                cls.created_at = now

            return client

    @classmethod
    async def start(cls) -> httpx.AsyncClient:
        return await cls.get_client()

    @classmethod
    async def stop(cls) -> None:
        await cls._close_and_discard()

    @classmethod
    def get(cls) -> httpx.AsyncClient:
        if cls._client is None:
            raise RuntimeError("HttpClientSingleton is not started. Call HttpClientSingleton.start() first.")
        return cls._client

    @staticmethod
    def json_loads(data: bytes) -> Any:
        return orjson.loads(data)

    @classmethod
    async def make_request(
        cls,
        method: str,
        url: str,
        *,
        headers: Optional[Mapping[str, str]] = None,
        params: Optional[Mapping[str, Any]] = None,
        json: Optional[Any] = None,
        content: Optional[bytes] = None,
        timeout: Optional[float] = None,
        follow_redirects: bool = False,
    ) -> httpx.Response:
        async def _request_with_client(active_client: httpx.AsyncClient) -> httpx.Response:
            async def _do_request() -> httpx.Response:
                return await active_client.request(
                    method=method,
                    url=url,
                    headers=headers,
                    params=params,
                    json=json,
                    content=content,
                    timeout=timeout,
                    follow_redirects=follow_redirects,
                )

            retry_on_result = retry_if_result(
                lambda r: isinstance(r, httpx.Response) and r.status_code == 503,
            )
            retry_on_exc = retry_if_exception_type(httpx.ConnectError)

            response: Optional[httpx.Response] = None
            async for attempt in AsyncRetrying(
                stop=stop_after_attempt(3),
                wait=wait_exponential(multiplier=0.2, min=0.2, max=2.0),
                retry=(retry_on_exc | retry_on_result),
                reraise=True,
            ):
                with attempt:
                    response = await _do_request()

            if response is None:
                raise RuntimeError("Request did not produce a response")

            return response

        client = await cls.get_client()
        try:
            return await _request_with_client(client)
        except (httpx.RemoteProtocolError, httpx.PoolTimeout, ConnectionResetError):
            logger.warning("Connection died. Reincarnating...")
            await cls._close_and_discard(expected_client=client)
            await asyncio.sleep(0.05 + (random.random() - 0.5) * 0.02)
            client = await cls.get_client()
            return await _request_with_client(client)
