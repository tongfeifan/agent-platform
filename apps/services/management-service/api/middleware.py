from typing import Optional

from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from core.security import decode_access_token
from packages.common.database.session import get_db
from packages.common.models.user import User
from packages.common.repositories.user_repository import UserRepository


# 公开路径列表（不需要认证）
PUBLIC_PATHS = {
    "/",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/api/management/users/register",
    "/api/management/users/login",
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
    
    return False


class AuthMiddleware(BaseHTTPMiddleware):
    """认证中间件 - 所有接口都需要登录"""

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

        token = authorization.replace("Bearer ", "")

        # 解码token
        payload = decode_access_token(token)
        if payload is None:
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Could not validate credentials"},
                headers={"WWW-Authenticate": "Bearer"},
            )

        # 获取用户ID
        user_id_str: Optional[str] = payload.get("sub")
        if user_id_str is None:
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Could not validate credentials"},
                headers={"WWW-Authenticate": "Bearer"},
            )

        try:
            user_id = int(user_id_str)
        except (ValueError, TypeError):
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Invalid user ID in token"},
                headers={"WWW-Authenticate": "Bearer"},
            )

        # 从数据库获取用户
        db_gen = get_db()
        db = next(db_gen)
        try:
            repository = UserRepository(db)
            user = repository.get(user_id)
            if user is None:
                return JSONResponse(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    content={"detail": "User not found"},
                    headers={"WWW-Authenticate": "Bearer"},
                )

            # 将用户信息存储到请求状态中
            request.state.user = user
            request.state.user_id = user_id

            response = await call_next(request)
            return response
        finally:
            try:
                next(db_gen, None)  # 完成生成器
            except StopIteration:
                pass
            db.close()

