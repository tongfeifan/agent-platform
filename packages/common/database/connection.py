import os
from pathlib import Path

from sqlalchemy import create_engine

# 根据环境变量选择数据库
# 默认使用 SQLite（开发环境）
# 生产环境设置 DATABASE_URL 环境变量，格式: postgresql://user:password@host:port/dbname
default_database_url = os.getenv("DATABASE_URL")
if default_database_url is None:
    # 如果没有设置 DATABASE_URL，使用项目根目录的绝对路径
    # 查找项目根目录（包含 pyproject.toml 的目录）
    current_path = Path(__file__).resolve()
    # 从 packages/common/database/connection.py 向上查找项目根目录
    project_root = current_path.parent.parent.parent.parent
    db_path = project_root / "agent_platform.db"
    default_database_url = f"sqlite:///{db_path}"

database_url = default_database_url

# SQLite 需要特殊配置
if database_url.startswith("sqlite"):
    engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False},
        echo=False,
    )
else:
    # PostgreSQL 配置
    engine = create_engine(
        database_url,
        pool_pre_ping=True,
        echo=False,
    )

