import time
from typing import Optional
import logging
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
from packages.common.database.session import get_db
from services.user_service import UserService
from sqlalchemy.exc import IntegrityError, OperationalError

# 公开路径列表（不需要认证）
PUBLIC_PATHS = {
    "/",
    "/docs",
    "/redoc",
    "/openapi.json",
}


def is_public_path(path: str) -> bool:
    """检查路径是否是公开路径"""
    # 标准化路径（移除尾随斜杠，处理双斜杠）
    normalized_path = path.rstrip("/")
    if normalized_path in PUBLIC_PATHS:
        return True
    
    # 检查是否是Swagger UI的静态资源
    if normalized_path.startswith("/static") or normalized_path.startswith("/docs"):
        return True
    
    # 检查是否是公开 API 路径 (创作者主页等)
    if normalized_path.startswith("/api/management/public"):
        return True
    
    return False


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
            user_id = getattr(request.state, "user_id", "Guest")
            
            logging.info(
                f"<== [Response] {request_info} - User: {user_id} - Trace: {trace_id} - "
                f"Status: {response.status_code} - Time: {process_time:.2f}ms"
            )
            return response
        except Exception as e:
            process_time = (time.time() - start_time) * 1000
            logging.exception(f"Unhandled error during {request_info}: {str(e)} (Time: {process_time:.2f}ms)")
            raise


class AuthMiddleware(BaseHTTPMiddleware):
    """认证中间件 - 处理 CloudBase 鉴权"""

    async def dispatch(self, request: Request, call_next):
        # 检查是否是公开路径
        if is_public_path(request.url.path):
            return await call_next(request)

        # 获取Authorization头
        authorization: Optional[str] = request.headers.get("Authorization")
        if not authorization:
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Not authenticated"},
                headers={"WWW-Authenticate": "Bearer"},
            )

        # 提取token
        if not authorization.startswith("Bearer "):
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Invalid authentication scheme"},
                headers={"WWW-Authenticate": "Bearer"},
            )

        token = authorization.replace("Bearer ", "", 1)

        # 验证 CloudBase token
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

        # 从数据库获取或创建用户
        db_gen = get_db()
        db = next(db_gen)
        try:
            user_service = UserService(db)
            try:
                user = user_service.get_or_create_user_by_cloudbase_uid(
                    cloudbase_uid=cloudbase_user_info.uid,
                    email=cloudbase_user_info.email,
                    phone_number=cloudbase_user_info.phone_number,
                    nick_name=cloudbase_user_info.nick_name,
                )
            except IntegrityError:
                # 唯一约束冲突/并发创建等场景：回滚并重试一次查询
                db.rollback()
                user = user_service.repository.get_by_cloudbase_uid(cloudbase_user_info.uid)
                if not user:
                    logging.exception("AuthMiddleware DB integrity error while mapping CloudBase user")
                    return JSONResponse(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        content={"detail": "Auth user mapping failed (integrity error)"},
                    )
            except OperationalError:
                db.rollback()
                logging.exception("AuthMiddleware DB operational error while mapping CloudBase user")
                return JSONResponse(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    content={"detail": "Database error while authenticating"},
                )
            except Exception:
                db.rollback()
                logging.exception("AuthMiddleware unexpected error while mapping CloudBase user")
                return JSONResponse(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    content={"detail": "Unexpected error while authenticating"},
                )

            # 将用户信息存储到请求状态中
            request.state.user_id = user.id
            return await call_next(request)
        finally:
            try:
                next(db_gen, None)
            except StopIteration:
                pass
            db.close()
