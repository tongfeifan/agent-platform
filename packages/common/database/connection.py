import os
from pathlib import Path

from sqlalchemy import create_engine

# 根据环境变量选择数据库
# 默认使用 SQLite（开发环境）
# 生产环境设置 DATABASE_URL 环境变量，格式: mysql://user:password@host:port/dbname
# 或者使用 pymysql 驱动: mysql+pymysql://user:password@host:port/dbname
default_database_url = os.getenv("DATABASE_URL")
if default_database_url is None:
    # 如果没有设置 DATABASE_URL，使用公共包目录的绝对路径
    # 从 packages/common/database/connection.py 向上查找 common 包目录
    current_path = Path(__file__).resolve()
    # packages/common/database/connection.py -> packages/common/database -> packages/common
    common_package_dir = current_path.parent.parent
    db_path = common_package_dir / "agent_platform.db"
    default_database_url = f"sqlite:///{db_path}"

database_url = default_database_url

# 如果使用 MySQL 但没有指定驱动，自动使用 pymysql
if database_url.startswith("mysql://") and not database_url.startswith("mysql+pymysql://"):
    database_url = database_url.replace("mysql://", "mysql+pymysql://", 1)

# SQLite 需要特殊配置
if database_url.startswith("sqlite"):
    engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False},
        echo=False,
    )
else:
    # MySQL 配置
    engine = create_engine(
        database_url,
        pool_pre_ping=True,
        echo=False,
    )

