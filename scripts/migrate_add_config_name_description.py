#!/usr/bin/env python3
"""
迁移脚本：为 agent config 中的 user_config 添加 name 和 description 字段

从 Agent 表的 name 和 description 字段中获取值，填充到 config JSON 中的 user_config.name 和 user_config.description

用法:
    python scripts/migrate_add_config_name_description.py [database_path]
    
如果不提供 database_path，将使用默认数据库路径
"""
import json
import sys
from pathlib import Path
from typing import Any, Dict, Optional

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
        # 检查表是否存在
        result = session.execute(
            text("SELECT name FROM sqlite_master WHERE type='table' AND name='agents'")
        )
        if not result.fetchone():
            print("agents 表不存在，跳过迁移")
            return
        
        # 获取所有 agents
        result = session.execute(text("SELECT id, name, description, config FROM agents"))
        agents = result.fetchall()
        
        if not agents:
            print("没有找到 agents 记录，跳过迁移")
            return
        
        print(f"找到 {len(agents)} 个 agents，开始检查并更新配置...")
        
        updated_count = 0
        
        for agent_id, agent_name, agent_description, config_json in agents:
            if config_json is None:
                # 如果没有配置，跳过
                continue
            
            try:
                # 解析 JSON 配置
                if isinstance(config_json, str):
                    config_data: Dict[str, Any] = json.loads(config_json)
                else:
                    config_data = config_json
                
                # 检查是否是新的 FullAgentConfig 格式
                if "user_config" not in config_data or "system_config" not in config_data:
                    # 旧格式，跳过（这些应该已经被处理或需要其他迁移）
                    continue
                
                user_config = config_data.get("user_config", {})
                
                # 检查是否需要更新
                needs_update = False
                
                # 如果缺少 name，从 Agent 表的 name 字段获取
                if "name" not in user_config or not user_config.get("name"):
                    if agent_name:
                        user_config["name"] = agent_name
                        needs_update = True
                    else:
                        print(f"警告: Agent {agent_id} 的 name 字段为空，无法填充到 config")
                
                # 如果缺少 description，从 Agent 表的 description 字段获取
                if "description" not in user_config or not user_config.get("description"):
                    if agent_description:
                        user_config["description"] = agent_description
                        needs_update = True
                    else:
                        # description 可以为空，使用空字符串
                        user_config["description"] = ""
                        needs_update = True
                
                if needs_update:
                    # 更新配置
                    config_data["user_config"] = user_config
                    
                    # 更新数据库
                    session.execute(
                        text("UPDATE agents SET config = :config WHERE id = :id"),
                        {
                            "config": json.dumps(config_data, ensure_ascii=False),
                            "id": agent_id,
                        },
                    )
                    updated_count += 1
                    print(f"✓ 已更新 Agent {agent_id} ({agent_name}) 的配置")
            
            except json.JSONDecodeError as e:
                print(f"✗ Agent {agent_id} 的配置 JSON 解析失败: {e}")
                continue
            except Exception as e:
                print(f"✗ 处理 Agent {agent_id} 时出错: {e}")
                continue
        
        # 提交事务
        session.commit()
        print(f"\n✓ 迁移完成：已更新 {updated_count} 个 agents 的配置")
        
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

