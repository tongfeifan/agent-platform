from typing import Generator

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from packages.common.database.session import get_db as _get_db
from packages.common.models.user import User


def get_db() -> Generator[Session, None, None]:
    """获取数据库会话的依赖注入"""
    yield from _get_db()


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    """获取当前已登录的用户。

    注意：不要直接把 ORM 对象塞进 request.state 后再关闭 session，
    否则在后续响应序列化时可能触发 DetachedInstanceError。
    因此这里始终用本次请求的 db session 通过 user_id 重新加载用户。
    """
    user_id: int | None = getattr(request.state, "user_id", None)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User ID not found in request state",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user: User | None = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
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

