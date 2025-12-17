from typing import Generator

from fastapi import Depends
from sqlalchemy.orm import Session

from packages.common.database.session import get_db as _get_db


def get_db() -> Generator[Session, None, None]:
    """获取数据库会话的依赖注入"""
    yield from _get_db()

