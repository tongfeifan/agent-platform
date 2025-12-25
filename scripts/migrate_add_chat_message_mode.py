#!/usr/bin/env python3
"""
迁移脚本：为 chat_messages 表添加 mode 字段

1. 添加 mode 列（默认值为 "debug"）
2. 创建新的索引包含 mode 字段

用法:
    python scripts/migrate_add_chat_message_mode.py [database_path]
    
如果不提供 database_path，将使用默认数据库路径
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker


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
    
    SessionLocal = sessionmaker(bind=db_engine)
    session = SessionLocal()
    
    try:
        # 步骤 1: 检查 chat_messages 表是否存在
        result = session.execute(
            text("SELECT name FROM sqlite_master WHERE type='table' AND name='chat_messages'")
        )
        if not result.fetchone():
            print("chat_messages 表不存在，跳过迁移")
            return
        
        # 步骤 2: 检查是否已有 mode 列
        result = session.execute(text("PRAGMA table_info(chat_messages)"))
        columns = [row[1] for row in result.fetchall()]
        
        if "mode" in columns:
            print("✓ chat_messages.mode 列已存在，跳过添加")
        else:
            print("添加 chat_messages.mode 列...")
            session.execute(text("""
                ALTER TABLE chat_messages ADD COLUMN mode VARCHAR(20) NOT NULL DEFAULT 'debug'
            """))
            session.commit()
            print("✓ chat_messages.mode 列添加成功")
        
        # 步骤 3: 检查并创建新索引
        result = session.execute(
            text("SELECT name FROM sqlite_master WHERE type='index' AND name='ix_chat_messages_agent_thread_mode'")
        )
        if result.fetchone():
            print("✓ 索引 ix_chat_messages_agent_thread_mode 已存在，跳过创建")
        else:
            print("创建索引 ix_chat_messages_agent_thread_mode...")
            session.execute(text("""
                CREATE INDEX ix_chat_messages_agent_thread_mode 
                ON chat_messages (agent_id, thread_id, mode)
            """))
            session.commit()
            print("✓ 索引创建成功")
        
        print("\n✓ 迁移完成")
        
    except Exception as e:
        session.rollback()
        print(f"✗ 迁移失败：{e}")
        import traceback
        traceback.print_exc()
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
        print("使用默认数据库路径")
        migrate()

