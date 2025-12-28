from typing import Optional

from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from core.cloudbase_auth import CloudBaseAuthError, verify_access_token
from packages.common.database.session import get_db
from packages.common.models.user import User
from services.user_service import UserService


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

        # 验证 CloudBase token
        try:
            cloudbase_user_info = verify_access_token(token)
        except CloudBaseAuthError as e:
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": f"Could not validate credentials: {str(e)}"},
                headers={"WWW-Authenticate": "Bearer"},
            )

        # 从数据库获取或创建用户
        db_gen = get_db()
        db = next(db_gen)
        try:
            user_service = UserService(db)
            user = user_service.get_or_create_user_by_cloudbase_uid(
                cloudbase_uid=cloudbase_user_info.uid,
                email=cloudbase_user_info.email,
                phone_number=cloudbase_user_info.phone_number,
            )

            # 将用户信息存储到请求状态中
            request.state.user = user
            request.state.user_id = user.id

            response = await call_next(request)
            return response
        finally:
            try:
                next(db_gen, None)  # 完成生成器
            except StopIteration:
                pass
            db.close()

