import os
import sys
from logging.config import fileConfig
from pathlib import Path

from sqlalchemy import engine_from_config
from sqlalchemy import pool

from alembic import context

# 设置 PYTHONPATH - 添加项目根目录到路径
current_path = Path(__file__).resolve()
# packages/common/alembic/env.py -> packages/common/alembic -> packages/common -> packages -> 项目根目录
project_root = current_path.parent.parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# 加载环境变量
from packages.common.config.env import load_env  # noqa: E402

# 在导入模型之前加载环境变量
load_env()

# 导入所有模型以确保 Alembic 能检测到表结构
from packages.common.models import Base  # noqa: E402

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
# IMPORTANT:
# - Our services configure logging at process startup (stdout + rotating file).
# - Alembic's default fileConfig() will reset root logger (e.g. root level WARNING in alembic.ini),
#   which makes application INFO "business logs" disappear after migrations.
# - Therefore, we disable Alembic logging reconfiguration by default. If needed, opt-in via env var.
if config.config_file_name is not None and os.getenv("ALEMBIC_CONFIGURE_LOGGING", "false").lower() == "true":
    fileConfig(config.config_file_name)

# add your model's MetaData object here
# for 'autogenerate' support
target_metadata = Base.metadata

# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def get_url() -> str:
    """从环境变量获取数据库连接 URL"""
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        # 如果使用 MySQL 但没有指定驱动，自动使用 pymysql
        if database_url.startswith("mysql://") and not database_url.startswith("mysql+pymysql://"):
            database_url = database_url.replace("mysql://", "mysql+pymysql://", 1)
        return database_url
    
    # 如果没有设置 DATABASE_URL，使用默认 SQLite 路径
    current_path = Path(__file__).resolve()
    common_package_dir = current_path.parent.parent
    db_path = common_package_dir / "agent_platform.db"
    return f"sqlite:///{db_path}"


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    url = get_url()
    connectable = engine_from_config(
        {"sqlalchemy.url": url},
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
