#!/usr/bin/env python3
"""
迁移脚本：添加 agent_versions 表和 Agent.published_version_id 字段

1. 创建 agent_versions 表
2. 为现有已发布的 Agent 创建版本记录
3. 添加 published_version_id 列到 agents 表并建立关联

用法:
    python scripts/migrate_add_agent_version.py [database_path]
    
如果不提供 database_path，将使用默认数据库路径
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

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
        # 步骤 1: 检查 agents 表是否存在
        result = session.execute(
            text("SELECT name FROM sqlite_master WHERE type='table' AND name='agents'")
        )
        if not result.fetchone():
            print("agents 表不存在，跳过迁移")
            return
        
        # 步骤 2: 创建 agent_versions 表
        print("创建 agent_versions 表...")
        result = session.execute(
            text("SELECT name FROM sqlite_master WHERE type='table' AND name='agent_versions'")
        )
        if result.fetchone():
            print("✓ agent_versions 表已存在，跳过创建")
        else:
            session.execute(text("""
                CREATE TABLE agent_versions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    agent_id INTEGER NOT NULL,
                    version VARCHAR(50) NOT NULL,
                    config JSON NOT NULL,
                    published_at DATETIME NOT NULL,
                    created_at DATETIME NOT NULL,
                    updated_at DATETIME NOT NULL,
                    FOREIGN KEY (agent_id) REFERENCES agents (id)
                )
            """))
            
            # 创建索引
            session.execute(text("""
                CREATE INDEX ix_agent_versions_agent_id ON agent_versions (agent_id)
            """))
            
            session.commit()
            print("✓ agent_versions 表创建成功")
        
        # 步骤 3: 检查 agents 表是否已有 published_version_id 列
        result = session.execute(text("PRAGMA table_info(agents)"))
        columns = [row[1] for row in result.fetchall()]
        
        if "published_version_id" in columns:
            print("✓ agents.published_version_id 列已存在，跳过添加")
        else:
            print("添加 agents.published_version_id 列...")
            session.execute(text("""
                ALTER TABLE agents ADD COLUMN published_version_id INTEGER
            """))
            
            # 创建索引
            session.execute(text("""
                CREATE INDEX ix_agents_published_version_id ON agents (published_version_id)
            """))
            
            session.commit()
            print("✓ agents.published_version_id 列添加成功")
        
        # 步骤 4: 为现有已发布的 Agent 创建版本记录
        print("\n查找已发布的 agents...")
        result = session.execute(text("""
            SELECT id, version, config, published_at 
            FROM agents 
            WHERE status = 'published' AND config IS NOT NULL
        """))
        published_agents = result.fetchall()
        
        if not published_agents:
            print("没有找到已发布的 agents，跳过版本创建")
            session.commit()
            return
        
        print(f"找到 {len(published_agents)} 个已发布的 agents，开始创建版本记录...")
        
        created_count = 0
        now = datetime.now(timezone.utc).isoformat()
        
        for agent_id, version, config_json, published_at in published_agents:
            try:
                # 解析配置
                if isinstance(config_json, str):
                    config_data = json.loads(config_json)
                else:
                    config_data = config_json
                
                # 如果 version 为空，使用默认版本号
                if not version:
                    version = "1.0.0"
                    # 更新 agent 的 version 字段
                    session.execute(
                        text("UPDATE agents SET version = :version WHERE id = :id"),
                        {"version": version, "id": agent_id}
                    )
                
                # 如果 published_at 为空，使用当前时间
                if not published_at:
                    published_at = now
                
                # 创建版本记录
                result = session.execute(text("""
                    INSERT INTO agent_versions (agent_id, version, config, published_at, created_at, updated_at)
                    VALUES (:agent_id, :version, :config, :published_at, :created_at, :updated_at)
                """), {
                    "agent_id": agent_id,
                    "version": version,
                    "config": json.dumps(config_data, ensure_ascii=False),
                    "published_at": published_at,
                    "created_at": now,
                    "updated_at": now,
                })
                
                version_id = result.lastrowid
                
                # 更新 agent 的 published_version_id
                session.execute(
                    text("UPDATE agents SET published_version_id = :version_id WHERE id = :id"),
                    {"version_id": version_id, "id": agent_id}
                )
                
                created_count += 1
                print(f"✓ 为 Agent {agent_id} 创建版本 {version} (version_id={version_id})")
                
            except json.JSONDecodeError as e:
                print(f"✗ Agent {agent_id} 的配置 JSON 解析失败: {e}")
                continue
            except Exception as e:
                print(f"✗ 处理 Agent {agent_id} 时出错: {e}")
                continue
        
        # 提交所有更改
        session.commit()
        print(f"\n✓ 迁移完成：")
        print(f"  - 创建了 {created_count} 个版本记录")
        print(f"  - 更新了 {created_count} 个 agents 的 published_version_id")
        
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

