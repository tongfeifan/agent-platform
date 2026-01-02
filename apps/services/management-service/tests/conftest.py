import os
import sys

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

# 添加项目根目录到 Python 路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from packages.common.models.base import Base
from packages.common.models.user import User
from packages.common.models.workspace import Workspace
from packages.common.models.agent import Agent
from packages.common.models.workspace_member import WorkspaceMember
from packages.common.models.chat_message import ChatMessage
from packages.common.models.chat_thread import ChatThread
from packages.common.models.chat_run import ChatRun
from packages.common.models.chat_run_event import ChatRunEvent


@pytest.fixture(scope="function")
def db_session() -> Session:
    """创建测试数据库会话（使用真实数据库，不mock）"""
    # 使用内存数据库进行测试
    test_engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    
    # 创建所有表
    Base.metadata.create_all(bind=test_engine)
    
    # 创建会话
    TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    session = TestSessionLocal()
    
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()
