from __future__ import annotations

from math import ceil

from fastapi import HTTPException
from starlette.requests import Request
from starlette.responses import Response


async def rate_limit_callback(request: Request, response: Response, pexpire: int):
    expire = ceil(pexpire / 1000)
    raise HTTPException(
        status_code=429,
        detail="Cool down",
        headers={"Retry-After": str(expire)},
    )
