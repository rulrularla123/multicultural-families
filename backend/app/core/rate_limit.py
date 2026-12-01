"""익명 ID 또는 클라이언트 IP 기준 슬라이딩 윈도 요청 제한."""

import math
import time
from collections import OrderedDict, deque
from collections.abc import Callable

from fastapi import HTTPException, Request

WINDOW_SECONDS = 60.0
_MAX_BUCKETS = 10_000
_buckets: OrderedDict[tuple[str, str], deque[float]] = OrderedDict()


def reset() -> None:
    """테스트용 요청 카운터 초기화."""
    _buckets.clear()


def _client_key(request: Request) -> str:
    cid = (request.headers.get("X-Client-Id") or "").strip()
    if 8 <= len(cid) <= 64:
        return f"cid:{cid}"
    host = request.client.host if request.client else "unknown"
    return f"ip:{host}"


def rate_limit(bucket: str, limit_getter: Callable[[], int]):
    """분당 limit_getter()회를 넘기면 429와 Retry-After를 반환하는 FastAPI 의존성."""

    async def _check(request: Request) -> None:
        limit = limit_getter()
        if limit <= 0:
            return
        now = time.monotonic()
        cutoff = now - WINDOW_SECONDS
        key = (bucket, _client_key(request))
        dq = _buckets.get(key)
        if dq is None:
            dq = deque()
            _buckets[key] = dq
        else:
            _buckets.move_to_end(key)
            while dq and dq[0] <= cutoff:
                dq.popleft()
        while len(_buckets) > _MAX_BUCKETS:
            _buckets.popitem(last=False)
        if len(dq) >= limit:
            retry_after = max(1, math.ceil(WINDOW_SECONDS - (now - dq[0])))
            raise HTTPException(
                status_code=429,
                detail="Too many requests. Please try again shortly.",
                headers={"Retry-After": str(retry_after)},
            )
        dq.append(now)

    return _check
