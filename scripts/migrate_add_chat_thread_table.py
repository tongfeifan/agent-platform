#!/usr/bin/env python3
"""
迁移脚本：创建 chat_threads 表

用于管理聊天会话，支持多会话和元数据存储。

用法:
    python scripts/migrate_add_chat_thread_table.py [database_path]
"""
import sys
from pathlib import Path
from datetime import datetime, timezone

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker


def migrate(database_path: str | None = None) -> None:
    """执行迁移：创建 chat_threads 表"""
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
        # 1. 创建 chat_threads 表
        # 检查表是否已存在
        result = session.execute(
            text("SELECT name FROM sqlite_master WHERE type='table' AND name='chat_threads'")
        )
        if result.fetchone():
            print("chat_threads 表已存在，跳过创建")
        else:
            create_table_sql = """
            CREATE TABLE chat_threads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_id INTEGER NOT NULL,
                thread_id VARCHAR(255) NOT NULL UNIQUE,
                title VARCHAR(255),
                mode VARCHAR(20) NOT NULL DEFAULT 'published',
                last_message_at DATETIME,
                message_count INTEGER DEFAULT 0,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (agent_id) REFERENCES agents(id)
            )
            """
            session.execute(text(create_table_sql))
            print("✓ 已创建 chat_threads 表")
            
            # 创建索引
            session.execute(text("CREATE INDEX ix_chat_threads_agent_mode ON chat_threads (agent_id, mode)"))
            session.execute(text("CREATE INDEX ix_chat_threads_thread_id ON chat_threads (thread_id)"))
            print("✓ 已创建 chat_threads 相关索引")

        # 2. 修改 chat_messages 表，添加 thread_id_fk 字段
        # 检查列是否已存在
        result = session.execute(text("PRAGMA table_info(chat_messages)"))
        columns = [row[1] for row in result.fetchall()]
        if "thread_id_fk" not in columns:
            session.execute(text("ALTER TABLE chat_messages ADD COLUMN thread_id_fk INTEGER REFERENCES chat_threads(id)"))
            print("✓ 已为 chat_messages 表添加 thread_id_fk 字段")
        else:
            print("chat_messages.thread_id_fk 字段已存在，跳过")

        # 3. 迁移现有数据：从 chat_messages 聚合生成 thread 记录
        print("正在迁移现有会话数据...")
        
        # 获取所有唯一的 (agent_id, thread_id, mode)
        msg_result = session.execute(text("""
            SELECT agent_id, thread_id, mode, MIN(created_at) as first_msg, MAX(created_at) as last_msg, COUNT(*) as msg_cnt
            FROM chat_messages
            GROUP BY agent_id, thread_id, mode
        """))
        
        threads_to_create = msg_result.fetchall()
        for row in threads_to_create:
            agent_id, thread_id, mode, first_msg, last_msg, msg_cnt = row
            
            # 检查 thread 是否已存在
            check_thread = session.execute(
                text("SELECT id FROM chat_threads WHERE thread_id = :tid"),
                {"tid": thread_id}
            ).fetchone()
            
            if not check_thread:
                # 获取第一条用户消息作为标题
                title_result = session.execute(text("""
                    SELECT content FROM chat_messages 
                    WHERE agent_id = :aid AND thread_id = :tid AND role = 'user'
                    ORDER BY created_at ASC LIMIT 1
                """), {"aid": agent_id, "tid": thread_id}).fetchone()
                
                title = "新对话"
                if title_result:
                    import json
                    try:
                        content = json.loads(title_result[0])
                        title = content.get("text", "新对话")[:50]
                    except:
                        pass
                
                # 插入 thread
                session.execute(text("""
                    INSERT INTO chat_threads (agent_id, thread_id, title, mode, last_message_at, message_count, created_at, updated_at)
                    VALUES (:aid, :tid, :title, :mode, :last_msg, :msg_cnt, :created, :updated)
                """), {
                    "aid": agent_id,
                    "tid": thread_id,
                    "title": title,
                    "mode": mode,
                    "last_msg": last_msg,
                    "msg_cnt": msg_cnt,
                    "created": first_msg,
                    "updated": last_msg
                })
                
                # 获取新插入的 thread id
                new_thread_id = session.execute(text("SELECT last_insert_rowid()")).fetchone()[0]
                
                # 更新消息关联
                session.execute(text("""
                    UPDATE chat_messages SET thread_id_fk = :tfk
                    WHERE agent_id = :aid AND thread_id = :tid
                """), {"tfk": new_thread_id, "aid": agent_id, "tid": thread_id})
        
        session.commit()
        print(f"✓ 成功迁移 {len(threads_to_create)} 个会话记录")
        
    except Exception as e:
        session.rollback()
        print(f"✗ 迁移失败：{e}")
        raise
    finally:
        session.close()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        db_path = sys.argv[1]
        migrate(db_path)
    else:
        migrate()

