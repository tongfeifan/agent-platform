from packages.common.database.migration import run_migrations


def init_db() -> None:
    """初始化数据库，运行所有 migration 确保数据库结构是最新的"""
    run_migrations()

