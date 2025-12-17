from packages.common.database.connection import engine
from packages.common.models.base import Base


def init_db() -> None:
    """初始化数据库，创建所有表"""
    Base.metadata.create_all(bind=engine)

