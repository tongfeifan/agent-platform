"""数据库 Migration 模块

使用 Alembic 在项目启动时自动运行数据库 migration
"""
import os
import sys
import logging
import time
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text

from packages.common.config.env import load_env
from packages.common.models import Base


logger = logging.getLogger(__name__)


def _redact_db_url(url: str) -> str:
    """Redact credentials in DATABASE_URL for logging."""
    # very small helper; keep it robust without extra deps
    if "@" not in url or "://" not in url:
        return url
    scheme, rest = url.split("://", 1)
    if "@" not in rest:
        return url
    creds, hostpart = rest.split("@", 1)
    if ":" in creds:
        user = creds.split(":", 1)[0]
        return f"{scheme}://{user}:***@{hostpart}"
    return f"{scheme}://***@{hostpart}"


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
    database_url = get_database_url()

    # 处理并发迁移锁定 (主要针对 SQLite)
    lock_file = project_root / "packages" / "common" / "migration.lock"
    if database_url.startswith("sqlite"):
        max_retries = 30
        retry_interval = 1
        for i in range(max_retries):
            try:
                # 尝试以独占模式创建文件
                fd = os.open(str(lock_file), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.close(fd)
                logger.info("Acquired migration lock")
                break
            except FileExistsError:
                if i == 0:
                    logger.info("Waiting for other process to finish migrations...")
                time.sleep(retry_interval)
                # 检查锁文件是否过时 (例如 60 秒前创建的，可能是进程崩溃了)
                try:
                    if time.time() - os.path.getmtime(str(lock_file)) > 60:
                        logger.warning("Found stale migration lock, removing it")
                        os.remove(str(lock_file))
                except Exception:
                    pass
        else:
            logger.error("Could not acquire migration lock after %d seconds", max_retries)
            # 继续尝试执行，让数据库自身的锁定机制去处理错误
    
    try:
        # 额外打印一些“确定性”信息，方便云托管排查：连接到哪个库、当前库名、迁移后是否真的生效
        try:
            logger.info("Running migrations with DATABASE_URL=%s", _redact_db_url(database_url))
            # 用同一个 url 做只读探测（不会修改任何数据）
            engine = create_engine(database_url, pool_pre_ping=True)
            with engine.connect() as conn:
                # 根据方言探测库名
                if database_url.startswith("sqlite"):
                    db_name = "sqlite_main"
                else:
                    db_name = conn.execute(text("SELECT DATABASE()")).scalar()
                logger.info("Migration DB probe: database=%s", db_name)
        except Exception:
            logger.exception("Migration DB probe failed (continuing to run alembic anyway)")
        
        # 使用 Alembic command API 运行 migration
        # upgrade 命令会自动检测并执行所有待执行的 migration
        command.upgrade(alembic_config, "head")

        # 迁移后验收：打印当前 revision，并检查 cloudbase_uid 列是否存在（如果是 MySQL / SQLite 都适用）
        try:
            engine = create_engine(database_url, pool_pre_ping=True)
            with engine.connect() as conn:
                rev = conn.execute(text("SELECT version_num FROM alembic_version")).scalar()
                logger.info("Migrations finished. alembic_version=%s", rev)
                # Column existence check (works for MySQL and SQLite)
                # MySQL: information_schema, SQLite: pragma_table_info
                try:
                    col = conn.execute(
                        text(
                            "SELECT COLUMN_NAME FROM information_schema.COLUMNS "
                            "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'users' AND COLUMN_NAME = 'cloudbase_uid'"
                        )
                    ).scalar()
                    logger.info("Schema check: users.cloudbase_uid exists=%s", bool(col))
                except Exception:
                    # likely not MySQL; try SQLite pragma
                    rows = conn.execute(text("PRAGMA table_info('users')")).fetchall()
                    exists = any(r[1] == "cloudbase_uid" for r in rows)
                    logger.info("Schema check: users.cloudbase_uid exists=%s", exists)
        except Exception:
            logger.exception("Migration post-check failed")
    finally:
        # 释放锁
        if database_url.startswith("sqlite") and lock_file.exists():
            try:
                os.remove(str(lock_file))
                logger.info("Released migration lock")
            except Exception:
                pass

