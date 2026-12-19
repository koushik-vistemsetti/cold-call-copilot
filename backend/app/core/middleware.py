import logging
import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.core.logging import new_request_id, request_id_var

log = logging.getLogger("app.http")


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        rid = new_request_id()
        start = time.perf_counter()
        response = await call_next(request)
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        log.info("request", extra={
            "route": request.url.path,
            "method": request.method,
            "status": response.status_code,
            "latency_ms": latency_ms,
        })
        response.headers["X-Request-ID"] = rid
        return response


class AIRequestTracker:
    """ContextVar-free helper: stores ai latency on request.state via middleware.
    Insights endpoints set request.state.ai_latency_ms directly."""
    pass
