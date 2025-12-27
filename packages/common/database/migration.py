"""数据库 Migration 模块

使用 Alembic 在项目启动时自动运行数据库 migration
"""
import os
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config

from packages.common.config.env import load_env
from packages.common.models import Base


def get_database_url() -> str:
    """从环境变量获取数据库连接 URL"""
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        # 如果使用 MySQL 但没有指定驱动，自动使用 pymysql
        if database_url.startswith("mysql://") and not database_url.startswith("mysql+pymysql://"):
            database_url = database_url.replace("mysql://", "mysql+pymysql://", 1)
        return database_url
    
    # 如果没有设置 DATABASE_URL，使用默认 SQLite 路径
    current_path = Path(__file__).resolve()
    # packages/common/database/migration.py -> packages/common/database -> packages/common
    common_package_dir = current_path.parent.parent
    db_path = common_package_dir / "agent_platform.db"
    return f"sqlite:///{db_path}"


def get_alembic_config() -> Config:
    """获取 Alembic 配置对象"""
    # 获取 alembic.ini 文件路径
    current_path = Path(__file__).resolve()
    # packages/common/database/migration.py -> packages/common/database -> packages/common
    common_package_dir = current_path.parent.parent
    alembic_ini_path = common_package_dir / "alembic.ini"
    
    # 创建 Alembic Config 对象
    config = Config(str(alembic_ini_path))
    
    # 设置数据库 URL
    database_url = get_database_url()
    config.set_main_option("sqlalchemy.url", database_url)
    
    return config


def run_migrations() -> None:
    """运行数据库 migration
    
    使用 Alembic 自动检测并执行所有待执行的 migration。
    Alembic 会自动判断哪些 migration 已经执行过，只执行新的 migration。
    """
    # 确保加载环境变量
    load_env()
    
    # 确保导入所有模型（Alembic 需要这些信息来检测表结构）
    # 通过导入 Base 来触发所有模型的注册
    _ = Base
    
    # 设置 PYTHONPATH（确保能找到所有模块）
    current_path = Path(__file__).resolve()
    # packages/common/database/migration.py -> packages/common/database -> packages/common -> packages -> 项目根目录
    project_root = current_path.parent.parent.parent.parent
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
    
    # 获取 Alembic 配置
    alembic_config = get_alembic_config()
    
    # 使用 Alembic command API 运行 migration
    # upgrade 命令会自动检测并执行所有待执行的 migration
    command.upgrade(alembic_config, "head")

