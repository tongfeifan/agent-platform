import uuid

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware


_TRACE_HEADER = "X-Trace-Id"
_INBOUND_TRACE_HEADERS = ("X-Trace-Id", "X-Request-Id")


class TraceIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        trace_id = None
        for header_name in _INBOUND_TRACE_HEADERS:
            value = request.headers.get(header_name)
            if value:
                trace_id = value
                break
        if not trace_id:
            trace_id = uuid.uuid4().hex

        request.state.trace_id = trace_id
        try:
            import sentry_sdk

            sentry_sdk.set_tag("trace_id", trace_id)
        except Exception:
            pass

        response = await call_next(request)
        response.headers.setdefault(_TRACE_HEADER, trace_id)
        return response
