import time
import logging
from typing import Optional
import asyncio

from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from packages.common.auth.cloudbase_auth import (
    CloudBaseAuthError,
    get_cached_user_info,
    put_cached_user_info,
    verify_access_token,
)


# 公开路径列表（不需要认证）
PUBLIC_PATHS = {
    "/",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/api/runtime/agents/published",
}


def is_public_path(path: str) -> bool:
    """检查路径是否是公开路径"""
    normalized_path = path.rstrip("/")
    if normalized_path in PUBLIC_PATHS:
        return True

    # Swagger UI 静态资源
    if normalized_path.startswith("/static") or normalized_path.startswith("/docs"):
        return True

    return False


class AuthMiddleware(BaseHTTPMiddleware):
    """认证中间件 - 处理 CloudBase 鉴权"""

    async def dispatch(self, request: Request, call_next):
        if is_public_path(request.url.path):
            return await call_next(request)

        authorization: Optional[str] = request.headers.get("Authorization")
        if not authorization:
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Not authenticated"},
                headers={"WWW-Authenticate": "Bearer"},
            )

        if not authorization.startswith("Bearer "):
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Invalid authentication scheme"},
                headers={"WWW-Authenticate": "Bearer"},
            )

        token = authorization.replace("Bearer ", "", 1)

        try:
            cached_user_info = get_cached_user_info(token)
            if cached_user_info is not None:
                cloudbase_user_info = cached_user_info
            else:
                cloudbase_user_info = await asyncio.to_thread(verify_access_token, token)
                put_cached_user_info(token, cloudbase_user_info)
        except CloudBaseAuthError as e:
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Could not validate credentials"},
                headers={"WWW-Authenticate": "Bearer"},
            )

        request.state.cloudbase_uid = cloudbase_user_info.uid
        request.state.cloudbase_phone_number = getattr(cloudbase_user_info, "phone_number", None)
        request.state.cloudbase_nick_name = getattr(cloudbase_user_info, "nick_name", None)
        return await call_next(request)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """请求日志中间件 - 记录所有请求的输入输出"""

    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        path = request.url.path
        method = request.method
        query_params = str(request.query_params)
        trace_id = getattr(request.state, "trace_id", None)
        
        request_info = f"{method} {path}"
        if query_params:
            request_info += f"?{query_params}"
            
        if trace_id:
            logging.info(f"==> [Request] {request_info} - Trace: {trace_id}")
        else:
            logging.info(f"==> [Request] {request_info}")

        try:
            response = await call_next(request)
            
            process_time = (time.time() - start_time) * 1000
            
            cloudbase_uid = getattr(request.state, "cloudbase_uid", "Guest")
            
            logging.info(
                f"<== [Response] {request_info} - User: {cloudbase_uid} - Trace: {trace_id} - "
                f"Status: {response.status_code} - Time: {process_time:.2f}ms"
            )
            return response
        except Exception as e:
            process_time = (time.time() - start_time) * 1000
            logging.exception(f"Unhandled error during {request_info}: {str(e)} (Time: {process_time:.2f}ms)")
            raise
