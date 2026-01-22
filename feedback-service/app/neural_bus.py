import asyncio
import datetime
import json
import os
import uuid
from typing import Any, Callable
from urllib.parse import quote

from redis.asyncio import Redis
from redis.asyncio.connection import ConnectionPool


def _utc_now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def _resolve_redis_url() -> str:
    url = (os.getenv("REDIS_URL") or "").strip()
    if url:
        return url

    host = (os.getenv("REDIS_HOST") or "localhost").strip() or "localhost"
    port = int((os.getenv("REDIS_PORT") or "6379").strip() or "6379")
    db = (os.getenv("REDIS_DB") or "0").strip() or "0"

    username = (os.getenv("REDIS_USERNAME") or "").strip()
    password = (os.getenv("REDIS_PASSWORD") or "").strip()

    auth = ""
    if username and password:
        auth = f"{quote(username, safe='')}:{quote(password, safe='')}@"
    elif password:
        auth = f":{quote(password, safe='')}@"
    elif username:
        auth = f"{quote(username, safe='')}@"

    return f"redis://{auth}{host}:{port}/{db}"


class DateTimeEncoder(json.JSONEncoder):
    def default(self, obj: Any):
        if isinstance(obj, (datetime.date, datetime.datetime)):
            return obj.isoformat()
        return super().default(obj)


class NeuralBus:
    def __init__(self, service_name: str):
        self.service_name = (str(service_name or "").strip() or "unknown")

        self._redis_url = _resolve_redis_url()
        self._publish_timeout_s = float(os.getenv("NEURAL_BUS_PUBLISH_TIMEOUT_S") or "2.0")
        self._reconnect_delay_s = float(os.getenv("NEURAL_BUS_RECONNECT_DELAY_S") or "5.0")
        self._socket_connect_timeout_s = float(os.getenv("NEURAL_BUS_SOCKET_CONNECT_TIMEOUT_S") or "2.0")
        self._socket_timeout_s = float(os.getenv("NEURAL_BUS_SOCKET_TIMEOUT_S") or "2.0")
        self._dlq_path = (os.getenv("NEURAL_BUS_DLQ_PATH") or "").strip() or os.path.join(
            os.getcwd(),
            f"neural_bus_dlq_{self.service_name}.jsonl",
        )

        self._pool = ConnectionPool.from_url(
            self._redis_url,
            decode_responses=True,
            socket_connect_timeout=self._socket_connect_timeout_s,
            socket_timeout=self._socket_timeout_s,
            socket_keepalive=True,
            health_check_interval=30,
        )
        self._redis = Redis(connection_pool=self._pool, retry_on_timeout=True)

        self._pubsub = None
        self._closed = False
        self._close_lock = asyncio.Lock()

    async def health_check(self) -> bool:
        if self._closed:
            return False
        try:
            result = await asyncio.wait_for(self._redis.ping(), timeout=self._publish_timeout_s)
            return bool(result)
        except Exception:
            return False

    async def close(self) -> None:
        async with self._close_lock:
            if self._closed:
                return
            self._closed = True

            pubsub = self._pubsub
            self._pubsub = None

            try:
                if pubsub is not None:
                    try:
                        await pubsub.close()
                    except Exception:
                        pass
            finally:
                try:
                    await self._redis.close()
                except Exception:
                    pass

                try:
                    await self._pool.disconnect()
                except Exception:
                    pass

    async def _write_dead_letter(self, record: dict) -> None:
        path = (self._dlq_path or "").strip()
        if not path:
            return

        line = json.dumps(record, cls=DateTimeEncoder, separators=(",", ":"))

        def _write() -> None:
            directory = os.path.dirname(path)
            if directory:
                os.makedirs(directory, exist_ok=True)
            with open(path, "a", encoding="utf-8") as f:
                f.write(line)
                f.write("\n")

        try:
            await asyncio.to_thread(_write)
        except Exception:
            return

    async def publish(self, channel: str, message: dict) -> bool:
        if self._closed:
            return False

        if not isinstance(channel, str) or not channel.strip():
            await self._write_dead_letter(
                {
                    "failed_at": _utc_now_iso(),
                    "source": self.service_name,
                    "error": "invalid_channel",
                    "channel": repr(channel),
                    "message": message,
                }
            )
            return False

        if not isinstance(message, dict):
            await self._write_dead_letter(
                {
                    "failed_at": _utc_now_iso(),
                    "source": self.service_name,
                    "error": "invalid_message_type",
                    "channel": channel,
                    "message": repr(message),
                }
            )
            return False

        envelope = {
            "id": uuid.uuid4().hex,
            "source": self.service_name,
            "timestamp": _utc_now_iso(),
            "data": message,
        }

        try:
            payload = json.dumps(envelope, cls=DateTimeEncoder, separators=(",", ":"))
        except Exception as exc:
            await self._write_dead_letter(
                {
                    "failed_at": _utc_now_iso(),
                    "source": self.service_name,
                    "error": f"serialization_error:{exc}",
                    "channel": channel,
                    "message": repr(message),
                }
            )
            return False

        try:
            await asyncio.wait_for(
                self._redis.publish(channel, payload),
                timeout=self._publish_timeout_s,
            )
            return True
        except Exception as exc:
            await self._write_dead_letter(
                {
                    "failed_at": _utc_now_iso(),
                    "source": self.service_name,
                    "error": str(exc),
                    "channel": channel,
                    "envelope": envelope,
                }
            )
            return False

    async def listen(self, channel: str, callback: Callable[[dict], Any]):
        if not isinstance(channel, str) or not channel.strip():
            return

        while not self._closed:
            pubsub = None
            try:
                pubsub = self._redis.pubsub()
                self._pubsub = pubsub

                await pubsub.subscribe(channel)
                print(f"[{self.service_name}] 👂 Connected to #{channel}")

                async for message in pubsub.listen():
                    if self._closed:
                        break

                    if not isinstance(message, dict) or message.get("type") != "message":
                        continue

                    raw = message.get("data")
                    if raw is None:
                        continue

                    try:
                        decoded = json.loads(raw)
                    except json.JSONDecodeError:
                        print(f"[{self.service_name}] ❌ Bad JSON received")
                        continue
                    except Exception as exc:
                        print(f"[{self.service_name}] ❌ Decode Error: {exc}")
                        continue

                    inner: dict
                    if isinstance(decoded, dict):
                        inner_val = decoded.get("data", {})
                        inner = inner_val if isinstance(inner_val, dict) else {}
                    else:
                        inner = {}

                    try:
                        result = callback(inner)
                        if asyncio.iscoroutine(result):
                            await result
                    except Exception as cb_err:
                        print(f"[{self.service_name}] 💥 Callback Error: {cb_err}")
                        continue

            except Exception as conn_err:
                if self._closed:
                    return
                print(f"[{self.service_name}] 🔌 Connection Lost: {conn_err}. Retrying in {int(self._reconnect_delay_s)}s...")
                await asyncio.sleep(self._reconnect_delay_s)
            finally:
                if pubsub is not None:
                    try:
                        await pubsub.close()
                    except Exception:
                        pass

                if self._pubsub is pubsub:
                    self._pubsub = None
