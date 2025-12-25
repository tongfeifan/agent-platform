#!/usr/bin/env python3
"""
迁移脚本：创建 chat_messages 表

用于存储用户视角的聊天记录，与 LangGraph state 分离

用法:
    python scripts/migrate_add_chat_message_table.py [database_path]
    
如果不提供 database_path，将使用默认数据库路径
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker


def migrate(database_path: str | None = None) -> None:
    """执行迁移：创建 chat_messages 表"""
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
    
    SessionLocal = sessionmaker(bind=db_engine)
    session = SessionLocal()
    
    try:
        # 检查表是否已存在
        result = session.execute(
            text("SELECT name FROM sqlite_master WHERE type='table' AND name='chat_messages'")
        )
        if result.fetchone():
            print("chat_messages 表已存在，跳过创建")
            return
        
        # 创建 chat_messages 表
        create_table_sql = """
        CREATE TABLE chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            agent_id INTEGER NOT NULL,
            thread_id VARCHAR(255) NOT NULL,
            role VARCHAR(50) NOT NULL,
            content JSON NOT NULL,
            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (agent_id) REFERENCES agents(id)
        )
        """
        session.execute(text(create_table_sql))
        print("✓ 已创建 chat_messages 表")
        
        # 创建索引：agent_id + thread_id 联合索引
        create_index_sql = """
        CREATE INDEX ix_chat_messages_agent_thread 
        ON chat_messages (agent_id, thread_id)
        """
        session.execute(text(create_index_sql))
        print("✓ 已创建 (agent_id, thread_id) 联合索引")
        
        # 创建索引：created_at 索引（用于排序）
        create_created_at_index_sql = """
        CREATE INDEX ix_chat_messages_created_at 
        ON chat_messages (created_at)
        """
        session.execute(text(create_created_at_index_sql))
        print("✓ 已创建 created_at 索引")
        
        # 提交事务
        session.commit()
        print("\n✓ 迁移完成：chat_messages 表已创建")
        
    except Exception as e:
        session.rollback()
        print(f"✗ 迁移失败：{e}")
        raise
    finally:
        session.close()


if __name__ == "__main__":
    # 如果提供了命令行参数，使用指定的数据库路径
    if len(sys.argv) > 1:
        db_path = sys.argv[1]
        print(f"使用指定的数据库路径: {db_path}")
        migrate(db_path)
    else:
        migrate()

