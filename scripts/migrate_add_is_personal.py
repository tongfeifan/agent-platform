#!/usr/bin/env python3
"""
迁移脚本：在 workspaces 表中添加 is_personal 列

SQLite 支持直接添加列，使用 ALTER TABLE ADD COLUMN

用法:
    python scripts/migrate_add_is_personal.py [database_path]
    
如果不提供 database_path，将使用默认数据库路径
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy import create_engine, text


def migrate(database_path: str | None = None) -> None:
    """执行迁移"""
    if database_path:
        # 使用指定的数据库路径
        if database_path.startswith("sqlite"):
            db_url = database_path
        else:
            db_url = f"sqlite:///{database_path}"
        db_engine = create_engine(
            db_url,
            connect_args={"check_same_thread": False},
            echo=False,
        )
    else:
        # 使用默认数据库连接
        from packages.common.database.connection import engine as db_engine
    
    with db_engine.connect() as conn:
        # 检查表是否存在
        result = conn.execute(
            text("SELECT name FROM sqlite_master WHERE type='table' AND name='workspaces'")
        )
        if not result.fetchone():
            print("workspaces 表不存在，跳过迁移")
            return

        # 检查 is_personal 列是否已存在
        result = conn.execute(text("PRAGMA table_info(workspaces)"))
        columns = [row[1] for row in result.fetchall()]
        
        if "is_personal" in columns:
            print("is_personal 列已存在，跳过迁移")
            return

        print("开始迁移：添加 workspaces.is_personal 列...")
        
        try:
            # 添加 is_personal 列，默认值为 False (0)
            conn.execute(text("""
                ALTER TABLE workspaces 
                ADD COLUMN is_personal BOOLEAN NOT NULL DEFAULT 0
            """))
            
            # 创建索引
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS ix_workspaces_is_personal 
                ON workspaces (is_personal)
            """))
            
            # 提交事务
            conn.commit()
            print("✓ 迁移完成：已添加 workspaces.is_personal 列")
            
        except Exception as e:
            conn.rollback()
            print(f"✗ 迁移失败：{e}")
            raise


if __name__ == "__main__":
    # 如果提供了命令行参数，使用指定的数据库路径
    if len(sys.argv) > 1:
        db_path = sys.argv[1]
        print(f"使用指定的数据库路径: {db_path}")
        migrate(db_path)
    else:
        migrate()

