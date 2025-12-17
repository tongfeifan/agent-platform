from typing import Generator

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from packages.common.database.session import get_db as _get_db
from packages.common.models.user import User


def get_db() -> Generator[Session, None, None]:
    """获取数据库会话的依赖注入"""
    yield from _get_db()


def get_current_user(request: Request) -> User:
    """从请求状态中获取当前已登录的用户（由中间件注入）"""
    user: User | None = getattr(request.state, "user", None)
    if user is None:
        # 这不应该发生，因为中间件已经验证了token
        # 但如果发生了，说明中间件没有正确设置用户
        from fastapi import HTTPException, status

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found in request state",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def get_current_user_id(request: Request) -> int:
    """从请求状态中获取当前已登录的用户ID（由中间件注入）"""
    user_id: int | None = getattr(request.state, "user_id", None)
    if user_id is None:
        from fastapi import HTTPException, status

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User ID not found in request state",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user_id

