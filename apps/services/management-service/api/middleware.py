from typing import Optional
import logging

from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from core.cloudbase_auth import CloudBaseAuthError, verify_access_token
from packages.common.database.session import get_db
from packages.common.models.user import User
from services.user_service import UserService
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError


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

        token = authorization.replace("Bearer ", "", 1)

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
            try:
                user = user_service.get_or_create_user_by_cloudbase_uid(
                    cloudbase_uid=cloudbase_user_info.uid,
                    email=cloudbase_user_info.email,
                    phone_number=cloudbase_user_info.phone_number,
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
            except OperationalError as e:
                # 最常见：数据库 schema 没跑迁移（例如缺少 users.cloudbase_uid）
                db.rollback()
                msg = str(e).lower()
                logging.exception("AuthMiddleware DB operational error while mapping CloudBase user")
                if "no such column" in msg or "unknown column" in msg:
                    return JSONResponse(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        content={
                            "detail": "Database schema mismatch. Please run alembic migrations (upgrade head)."
                        },
                    )
                return JSONResponse(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    content={"detail": "Database error while authenticating"},
                )
            except SQLAlchemyError:
                db.rollback()
                logging.exception("AuthMiddleware DB error while mapping CloudBase user")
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

