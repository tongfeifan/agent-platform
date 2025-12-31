import os
import sys

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

# 添加项目根目录到 Python 路径（必须在导入 packages 之前）
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# 在测试开始前加载环境变量（包括 .env 文件）
from packages.common.config.env import load_env
load_env()


@pytest.fixture(scope="session", autouse=True)
def clear_proxy_env():
    """清除代理环境变量，避免测试时使用代理"""
    # 保存原始值
    original_proxy = {}
    for key in ["HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ALL_PROXY", "all_proxy"]:
        original_proxy[key] = os.environ.get(key)
        if key in os.environ:
            del os.environ[key]
    
    yield
    
    # 恢复原始值
    for key, value in original_proxy.items():
        if value is not None:
            os.environ[key] = value


@pytest.fixture(scope="session", autouse=True)
def ensure_dummy_llm_key():
    """为单元测试提供一个兜底的 LLM key，避免构建 agent 实例时因缺少 key 直接失败。

    注意：真正的 LLM 端到端测试应使用显式的 RUN_LLM_TESTS=1，并配置真实 key。
    """
    if (
        not os.environ.get("DEFAULT_LLM_API_KEY")
        and not os.environ.get("OPENAI_API_KEY")
        and not os.environ.get("OPENAI_AUTH_TOKEN")
        and not os.environ.get("ANTHROPIC_API_KEY")
        and not os.environ.get("ANTHROPIC_AUTH_TOKEN")
    ):
        os.environ["OPENAI_API_KEY"] = "test"
    yield

from packages.common.models.base import Base
from packages.common.models.user import User
from packages.common.models.workspace import Workspace
from packages.common.models.agent import Agent, AgentStatus
from packages.common.models.workspace_member import WorkspaceMember
from packages.common.models.chat_run import ChatRun  # noqa: F401
from packages.common.models.chat_run_event import ChatRunEvent  # noqa: F401
from packages.common.config.config_manager import merge_configs, serialize_full_config
from packages.common.config.system_config import get_system_config
from packages.common.schemas.agent_config import AgentConfig, FullAgentConfig


@pytest.fixture(scope="function")
def db_session() -> Session:
    """创建测试数据库会话（使用真实数据库，不mock）"""
    # 使用内存数据库进行测试（StaticPool 确保跨线程共享同一连接；TestClient 会在不同线程执行请求）
    test_engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    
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


@pytest.fixture
def test_user(db_session: Session) -> User:
    """创建测试用户"""
    from packages.common.repositories.user_repository import UserRepository
    
    user_repo = UserRepository(db_session)
    user = User(
        username="testuser",
        email="test@example.com",
        nick_name="Test User",
        hashed_password="hashed_password",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def test_workspace(db_session: Session, test_user: User) -> Workspace:
    """创建测试工作空间"""
    from packages.common.repositories.workspace_repository import WorkspaceRepository
    from packages.common.models.workspace_member import WorkspaceMember, WorkspaceRole
    
    workspace_repo = WorkspaceRepository(db_session)
    workspace = Workspace(
        name="Test Workspace",
        description="Test Description",
        is_personal=False,
    )
    db_session.add(workspace)
    db_session.commit()
    db_session.refresh(workspace)
    
    # 添加工作空间成员
    member = WorkspaceMember(
        workspace_id=workspace.id,
        user_id=test_user.id,
        role=WorkspaceRole.OWNER,
    )
    db_session.add(member)
    db_session.commit()
    
    return workspace


@pytest.fixture
def sample_agent_config() -> AgentConfig:
    """创建示例智能体配置"""
    return AgentConfig(
        name="Test Agent",
        description="Test Description",
        instructions="You are a helpful assistant.",
        tools=[],
        subagents=[],
    )


@pytest.fixture
def test_agent(db_session: Session, test_workspace: Workspace, sample_agent_config: AgentConfig) -> Agent:
    """创建测试智能体"""
    from packages.common.repositories.agent_repository import AgentRepository
    
    # 合并用户配置和系统配置
    system_config = get_system_config()
    full_config = merge_configs(sample_agent_config, system_config)
    
    # 序列化配置
    config_dict = serialize_full_config(full_config)
    
    agent_repo = AgentRepository(db_session)
    agent = Agent(
        name="Test Agent",
        description="Test Description",
        workspace_id=test_workspace.id,
        status=AgentStatus.DRAFT,
        config=config_dict,
    )
    db_session.add(agent)
    db_session.commit()
    db_session.refresh(agent)
    return agent


@pytest.fixture
def published_agent(db_session: Session, test_workspace: Workspace, sample_agent_config: AgentConfig) -> Agent:
    """创建已发布的测试智能体"""
    from datetime import datetime, timezone
    from packages.common.repositories.agent_repository import AgentRepository
    from packages.common.models.agent_version import AgentVersion
    
    # 合并用户配置和系统配置
    system_config = get_system_config()
    full_config = merge_configs(sample_agent_config, system_config)
    
    # 序列化配置
    config_dict = serialize_full_config(full_config)
    
    agent_repo = AgentRepository(db_session)
    agent = Agent(
        name="Published Agent",
        description="Published Description",
        workspace_id=test_workspace.id,
        status=AgentStatus.DRAFT,  # 先创建为 DRAFT
        version="1.0.0",
        config=config_dict,
    )
    db_session.add(agent)
    db_session.commit()
    db_session.refresh(agent)
    
    # 创建 AgentVersion 记录（模拟发布过程）
    agent_version = AgentVersion(
        agent_id=agent.id,
        version="1.0.0",
        config=config_dict,
        published_at=datetime.now(timezone.utc),
    )
    db_session.add(agent_version)
    db_session.commit()
    db_session.refresh(agent_version)
    
    # 更新 agent 状态为 PUBLISHED 并设置 published_version_id
    agent.status = AgentStatus.PUBLISHED
    agent.published_version_id = agent_version.id
    db_session.commit()
    db_session.refresh(agent)
    
    return agent
