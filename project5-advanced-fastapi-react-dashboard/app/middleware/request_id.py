import re
import time
import uuid

import structlog
from fastapi import Request, Response

REQUEST_ID_HEADER = "X-Request-ID"
_SAFE_REQUEST_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")

logger = structlog.get_logger("netpulse.http")


def resolve_request_id(raw_value: str | None) -> str:
    if raw_value and _SAFE_REQUEST_ID.fullmatch(raw_value):
        return raw_value
    return uuid.uuid4().hex


def _route_path(request: Request) -> str:
    route = request.scope.get("route")
    return getattr(route, "path", None) or request.url.path


async def request_id_middleware(request: Request, call_next) -> Response:
    structlog.contextvars.clear_contextvars()
    request_id = resolve_request_id(request.headers.get(REQUEST_ID_HEADER))
    structlog.contextvars.bind_contextvars(request_id=request_id)
    started = time.perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers[REQUEST_ID_HEADER] = request_id
        return response
    except Exception as exc:
        logger.exception("unhandled_exception", error_type=type(exc).__name__)
        raise
    finally:
        logger.info(
            "request_completed",
            method=request.method,
            path=_route_path(request),
            status_code=status_code,
            duration_ms=round((time.perf_counter() - started) * 1000, 2),
        )
        structlog.contextvars.clear_contextvars()
