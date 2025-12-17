#!/usr/bin/env python3
"""
迁移脚本：从 workspaces 表中移除 owner_id 列

SQLite 不支持直接删除列，需要：
1. 创建新表（没有 owner_id）
2. 复制数据
3. 删除旧表
4. 重命名新表
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy import text
from packages.common.database.connection import engine


def migrate() -> None:
    """执行迁移"""
    with engine.connect() as conn:
        # 检查表是否存在
        result = conn.execute(
            text("SELECT name FROM sqlite_master WHERE type='table' AND name='workspaces'")
        )
        if not result.fetchone():
            print("workspaces 表不存在，跳过迁移")
            return

        # 检查 owner_id 列是否存在
        result = conn.execute(text("PRAGMA table_info(workspaces)"))
        columns = [row[1] for row in result.fetchall()]
        
        if "owner_id" not in columns:
            print("owner_id 列不存在，跳过迁移")
            return

        print("开始迁移：移除 workspaces.owner_id 列...")
        
        try:
            # 1. 创建新表（没有 owner_id）
            conn.execute(text("""
                CREATE TABLE workspaces_new (
                    id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
                    name VARCHAR(255) NOT NULL,
                    description TEXT,
                    created_at DATETIME NOT NULL,
                    updated_at DATETIME NOT NULL
                )
            """))
            
            # 2. 复制数据（排除 owner_id）
            conn.execute(text("""
                INSERT INTO workspaces_new (id, name, description, created_at, updated_at)
                SELECT id, name, description, created_at, updated_at
                FROM workspaces
            """))
            
            # 3. 删除旧表
            conn.execute(text("DROP TABLE workspaces"))
            
            # 4. 重命名新表
            conn.execute(text("ALTER TABLE workspaces_new RENAME TO workspaces"))
            
            # 5. 重新创建索引
            conn.execute(text("CREATE INDEX ix_workspaces_name ON workspaces (name)"))
            
            # 提交事务
            conn.commit()
            print("✓ 迁移完成：已移除 workspaces.owner_id 列")
            
        except Exception as e:
            conn.rollback()
            print(f"✗ 迁移失败：{e}")
            raise


if __name__ == "__main__":
    migrate()

