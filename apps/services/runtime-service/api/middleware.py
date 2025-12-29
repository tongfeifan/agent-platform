import time
import logging
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """请求日志中间件 - 记录所有请求的输入输出"""

    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        path = request.url.path
        method = request.method
        query_params = str(request.query_params)
        
        request_info = f"{method} {path}"
        if query_params:
            request_info += f"?{query_params}"
            
        logging.info(f"==> [Request] {request_info}")

        try:
            response = await call_next(request)
            
            process_time = (time.time() - start_time) * 1000
            
            # Runtime 暂时没有鉴权中间件，所以 user_id 默认为 Guest
            user_id = getattr(request.state, "user_id", "Guest")
            
            logging.info(
                f"<== [Response] {request_info} - User: {user_id} - "
                f"Status: {response.status_code} - Time: {process_time:.2f}ms"
            )
            return response
        except Exception as e:
            process_time = (time.time() - start_time) * 1000
            logging.exception(f"Unhandled error during {request_info}: {str(e)} (Time: {process_time:.2f}ms)")
            raise

