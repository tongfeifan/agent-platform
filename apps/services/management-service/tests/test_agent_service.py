import pytest
from datetime import datetime
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from packages.common.models.agent import Agent, AgentStatus
from schemas.agent import AgentCreate, AgentUpdate
from services.agent_service import AgentService
from services.publish_service import PublishService
from services.user_service import UserService
from services.workspace_service import WorkspaceService


class TestAgentService:
    """智能体服务测试"""

    @pytest.fixture
    def test_user(self, db_session: Session) -> int:
        """创建测试用户"""
        from schemas.user import UserRegister
        
        user_service = UserService(db_session)
        user_data = UserRegister(
            username="testuser",
            email="test@example.com",
            nick_name="Test User",
            password="password123",
        )
        user = user_service.register_user(user_data)
        return user.id

    @pytest.fixture
    def test_workspace(self, db_session: Session, test_user: int) -> int:
        """创建测试工作空间"""
        from schemas.workspace import WorkspaceCreate
        
        workspace_service = WorkspaceService(db_session)
        workspace_data = WorkspaceCreate(
            name="Test Workspace",
            description="Test Description",
        )
        workspace = workspace_service.create_workspace(workspace_data, test_user)
        return workspace.id

    def test_create_agent_success(self, db_session: Session, test_workspace: int):
        """测试成功创建智能体"""
        service = AgentService(db_session)
        agent_data = AgentCreate(
            name="Test Agent",
            description="Test Description",
            workspace_id=test_workspace,
        )
        
        agent = service.create_agent(agent_data)
        
        assert agent.id is not None
        assert agent.name == "Test Agent"
        assert agent.description == "Test Description"
        assert agent.workspace_id == test_workspace
        assert agent.status == AgentStatus.DRAFT  # 默认状态
        assert agent.version == "0.0.1"  # 初始配置版本
        assert agent.created_at is not None

    def test_create_agent_invalid_workspace(self, db_session: Session):
        """测试使用不存在的工作空间创建智能体"""
        service = AgentService(db_session)
        agent_data = AgentCreate(
            name="Test Agent",
            description="Test Description",
            workspace_id=999,  # 不存在的工作空间ID
        )
        
        with pytest.raises(HTTPException) as exc_info:
            service.create_agent(agent_data)
        
        assert exc_info.value.status_code == status.HTTP_404_NOT_FOUND
        assert "Workspace not found" in exc_info.value.detail

    def test_get_agent_success(self, db_session: Session, test_workspace: int):
        """测试成功获取智能体"""
        service = AgentService(db_session)
        agent_data = AgentCreate(
            name="Test Agent",
            description="Test Description",
            workspace_id=test_workspace,
        )
        created_agent = service.create_agent(agent_data)
        
        agent = service.get_agent(created_agent.id)
        
        assert agent.id == created_agent.id
        assert agent.name == "Test Agent"
        assert agent.workspace_id == test_workspace

    def test_get_agent_not_found(self, db_session: Session):
        """测试获取不存在的智能体"""
        service = AgentService(db_session)
        
        with pytest.raises(HTTPException) as exc_info:
            service.get_agent(999)
        
        assert exc_info.value.status_code == status.HTTP_404_NOT_FOUND
        assert "Agent not found" in exc_info.value.detail

    def test_get_agents_empty(self, db_session: Session):
        """测试获取空智能体列表"""
        service = AgentService(db_session)
        
        agents = service.get_agents()
        
        assert len(agents) == 0

    def test_get_agents_by_workspace(self, db_session: Session, test_workspace: int):
        """测试按工作空间获取智能体列表"""
        service = AgentService(db_session)
        
        # 创建多个智能体
        for i in range(3):
            agent_data = AgentCreate(
                name=f"Agent {i}",
                description=f"Description {i}",
                workspace_id=test_workspace,
            )
            service.create_agent(agent_data)
        
        # 获取该工作空间的所有智能体
        agents = service.get_agents(workspace_id=test_workspace)
        
        assert len(agents) == 3
        for agent in agents:
            assert agent.workspace_id == test_workspace

    def test_get_agents_all(self, db_session: Session, test_user: int, test_workspace: int):
        """测试获取所有智能体"""
        from schemas.user import UserRegister
        from schemas.workspace import WorkspaceCreate
        
        service = AgentService(db_session)
        workspace_service = WorkspaceService(db_session)
        
        # 创建第二个工作空间
        workspace2_data = WorkspaceCreate(
            name="Workspace 2",
            description="Description 2",
        )
        workspace2 = workspace_service.create_workspace(workspace2_data, test_user)
        
        # 为两个工作空间创建智能体
        for i in range(2):
            agent_data = AgentCreate(
                name=f"Agent {i}",
                description=f"Description {i}",
                workspace_id=test_workspace,
            )
            service.create_agent(agent_data)
        
        agent_data = AgentCreate(
            name="Workspace2 Agent",
            description="Workspace2 Description",
            workspace_id=workspace2.id,
        )
        service.create_agent(agent_data)
        
        # 获取所有智能体
        agents = service.get_agents()
        
        assert len(agents) == 3

    def test_get_agents_with_pagination(self, db_session: Session, test_workspace: int):
        """测试分页获取智能体列表"""
        service = AgentService(db_session)
        
        # 创建多个智能体
        for i in range(5):
            agent_data = AgentCreate(
                name=f"Agent {i}",
                description=f"Description {i}",
                workspace_id=test_workspace,
            )
            service.create_agent(agent_data)
        
        # 测试分页
        agents = service.get_agents(workspace_id=test_workspace, skip=0, limit=3)
        assert len(agents) == 3
        
        agents = service.get_agents(workspace_id=test_workspace, skip=3, limit=3)
        assert len(agents) == 2

    def test_update_agent_success(self, db_session: Session, test_workspace: int):
        """测试成功更新智能体"""
        service = AgentService(db_session)
        agent_data = AgentCreate(
            name="Test Agent",
            description="Test Description",
            workspace_id=test_workspace,
        )
        created_agent = service.create_agent(agent_data)
        
        update_data = AgentUpdate(
            name="Updated Agent",
            description="Updated Description",
        )
        
        updated_agent = service.update_agent(created_agent.id, update_data)
        
        assert updated_agent.name == "Updated Agent"
        assert updated_agent.description == "Updated Description"
        assert updated_agent.workspace_id == test_workspace  # workspace_id 不应该改变

    def test_update_agent_partial(self, db_session: Session, test_workspace: int):
        """测试部分更新智能体"""
        service = AgentService(db_session)
        agent_data = AgentCreate(
            name="Test Agent",
            description="Test Description",
            workspace_id=test_workspace,
        )
        created_agent = service.create_agent(agent_data)
        
        update_data = AgentUpdate(name="Updated Name")
        
        updated_agent = service.update_agent(created_agent.id, update_data)
        
        assert updated_agent.name == "Updated Name"
        assert updated_agent.description == "Test Description"  # 未更新

    def test_update_agent_not_found(self, db_session: Session):
        """测试更新不存在的智能体"""
        service = AgentService(db_session)
        update_data = AgentUpdate(name="New Name")
        
        with pytest.raises(HTTPException) as exc_info:
            service.update_agent(999, update_data)
        
        assert exc_info.value.status_code == status.HTTP_404_NOT_FOUND
        assert "Agent not found" in exc_info.value.detail

    def test_delete_agent_success(self, db_session: Session, test_workspace: int):
        """测试成功删除智能体"""
        service = AgentService(db_session)
        agent_data = AgentCreate(
            name="Test Agent",
            description="Test Description",
            workspace_id=test_workspace,
        )
        created_agent = service.create_agent(agent_data)
        
        result = service.delete_agent(created_agent.id)
        
        assert result is True
        
        # 验证智能体已被删除
        with pytest.raises(HTTPException) as exc_info:
            service.get_agent(created_agent.id)
        
        assert exc_info.value.status_code == status.HTTP_404_NOT_FOUND

    def test_delete_agent_not_found(self, db_session: Session):
        """测试删除不存在的智能体"""
        service = AgentService(db_session)
        
        with pytest.raises(HTTPException) as exc_info:
            service.delete_agent(999)
        
        assert exc_info.value.status_code == status.HTTP_404_NOT_FOUND
        assert "Agent not found" in exc_info.value.detail

    def test_publish_agent_success(self, db_session: Session, test_workspace: int):
        """测试成功发布智能体 - 应创建版本快照"""
        from packages.common.schemas.agent_config import AgentConfig
        from packages.common.repositories.agent_version_repository import AgentVersionRepository

        service = AgentService(db_session)
        publish_service = PublishService(db_session)
        version_repo = AgentVersionRepository(db_session)
        
        config = AgentConfig(
            name="Test Agent Config",
            description="Test Description",
            instructions="Test instructions",
        )
        agent_data = AgentCreate(
            name="Test Agent",
            description="Test Description",
            workspace_id=test_workspace,
            config=config,
        )
        created_agent = service.create_agent(agent_data)
        
        assert created_agent.status == AgentStatus.DRAFT
        
        version = "1.0.0"
        published_agent = publish_service.publish_agent(created_agent.id, version)
        
        assert published_agent.status == AgentStatus.PUBLISHED
        assert published_agent.version == version
        assert published_agent.published_at is not None
        assert isinstance(published_agent.published_at, datetime)
        assert published_agent.published_version_id is not None
        
        # 验证创建了版本记录
        agent_version = version_repo.get(published_agent.published_version_id)
        assert agent_version is not None
        assert agent_version.agent_id == created_agent.id
        assert agent_version.version == version
        assert agent_version.config is not None

    def test_publish_agent_new_version_replaces_old(self, db_session: Session, test_workspace: int):
        """测试发布新版本会取消旧版本 - 只保留一个发布版本"""
        from packages.common.schemas.agent_config import AgentConfig
        from packages.common.repositories.agent_version_repository import AgentVersionRepository

        service = AgentService(db_session)
        publish_service = PublishService(db_session)
        version_repo = AgentVersionRepository(db_session)
        
        config = AgentConfig(
            name="Test Agent Config",
            description="Test Description",
            instructions="Test instructions",
        )
        agent_data = AgentCreate(
            name="Test Agent",
            description="Test Description",
            workspace_id=test_workspace,
            config=config,
        )
        created_agent = service.create_agent(agent_data)
        
        # 第一次发布
        published_v1 = publish_service.publish_agent(created_agent.id, "1.0.0")
        v1_version_id = published_v1.published_version_id
        
        assert published_v1.status == AgentStatus.PUBLISHED
        assert published_v1.version == "1.0.0"
        
        # 发布新版本
        published_v2 = publish_service.publish_agent(created_agent.id, "2.0.0")
        
        assert published_v2.status == AgentStatus.PUBLISHED
        assert published_v2.version == "2.0.0"
        assert published_v2.published_version_id != v1_version_id
        
        # 验证两个版本记录都存在（历史保留）
        v1_record = version_repo.get(v1_version_id)
        v2_record = version_repo.get(published_v2.published_version_id)
        assert v1_record is not None
        assert v2_record is not None
        
        # 但只有 v2 是当前发布版本
        agent = service.get_agent(created_agent.id)
        assert agent.published_version_id == published_v2.published_version_id

    def test_publish_agent_not_found(self, db_session: Session):
        """测试发布不存在的智能体"""
        publish_service = PublishService(db_session)
        
        with pytest.raises(HTTPException) as exc_info:
            publish_service.publish_agent(999, "1.0.0")
        
        assert exc_info.value.status_code == status.HTTP_404_NOT_FOUND
        assert "Agent not found" in exc_info.value.detail

    def test_unpublish_agent_success(self, db_session: Session, test_workspace: int):
        """测试成功取消发布智能体 - 清除发布版本关联"""
        from packages.common.schemas.agent_config import AgentConfig
        from packages.common.repositories.agent_version_repository import AgentVersionRepository

        service = AgentService(db_session)
        publish_service = PublishService(db_session)
        version_repo = AgentVersionRepository(db_session)
        
        config = AgentConfig(
            name="Test Agent Config",
            description="Test Description",
            instructions="Test instructions",
        )
        agent_data = AgentCreate(
            name="Test Agent",
            description="Test Description",
            workspace_id=test_workspace,
            config=config,
        )
        created_agent = service.create_agent(agent_data)
        
        # 先发布
        published_agent = publish_service.publish_agent(created_agent.id, "1.0.0")
        version_id = published_agent.published_version_id
        
        # 取消发布
        unpublished_agent = service.unpublish_agent(created_agent.id)
        
        assert unpublished_agent.status == AgentStatus.DRAFT
        assert unpublished_agent.published_at is None
        assert unpublished_agent.published_version_id is None
        
        # 验证版本记录仍然存在（历史保留）
        version_record = version_repo.get(version_id)
        assert version_record is not None

    def test_config_modification_not_affect_published_version(self, db_session: Session, test_workspace: int):
        """测试配置修改不影响已发布版本 - 验证配置隔离"""
        from packages.common.schemas.agent_config import AgentConfig
        from packages.common.repositories.agent_version_repository import AgentVersionRepository

        service = AgentService(db_session)
        publish_service = PublishService(db_session)
        version_repo = AgentVersionRepository(db_session)
        
        # 创建并发布
        config = AgentConfig(
            name="Original Config",
            description="Original Description",
            instructions="Original instructions",
        )
        agent_data = AgentCreate(
            name="Test Agent",
            description="Test Description",
            workspace_id=test_workspace,
            config=config,
        )
        created_agent = service.create_agent(agent_data)
        published_agent = publish_service.publish_agent(created_agent.id, "1.0.0")
        
        # 获取已发布版本的配置快照
        version_record = version_repo.get(published_agent.published_version_id)
        original_config = version_record.config
        
        # 修改 Agent 配置
        new_config = AgentConfig(
            name="Modified Config",
            description="Modified Description",
            instructions="Modified instructions",
        )
        service.update_agent_config(created_agent.id, new_config)
        
        # 获取修改后的 Agent
        updated_agent = service.get_agent(created_agent.id)
        updated_agent_config = service.get_agent_config(created_agent.id)
        
        # 验证 Agent 的配置已修改
        assert updated_agent_config.name == "Modified Config"
        
        # 验证已发布版本的配置未受影响（配置隔离）
        version_record_after = version_repo.get(published_agent.published_version_id)
        assert version_record_after.config == original_config
        
        # 进一步验证配置内容
        from packages.common.config.config_manager import deserialize_full_config, extract_user_config
        published_config = extract_user_config(deserialize_full_config(version_record_after.config))
        assert published_config.name == "Original Config"
        assert published_config.instructions == "Original instructions"
    
    def test_unpublish_agent_already_draft(self, db_session: Session, test_workspace: int):
        """测试取消发布已经是草稿状态的智能体"""
        service = AgentService(db_session)
        agent_data = AgentCreate(
            name="Test Agent",
            description="Test Description",
            workspace_id=test_workspace,
        )
        created_agent = service.create_agent(agent_data)
        
        # 尝试取消发布草稿状态的智能体
        with pytest.raises(HTTPException) as exc_info:
            service.unpublish_agent(created_agent.id)
        
        assert exc_info.value.status_code == status.HTTP_400_BAD_REQUEST
        assert "Agent is already in draft status" in exc_info.value.detail

    def test_unpublish_agent_not_found(self, db_session: Session):
        """测试取消发布不存在的智能体"""
        service = AgentService(db_session)
        
        with pytest.raises(HTTPException) as exc_info:
            service.unpublish_agent(999)
        
        assert exc_info.value.status_code == status.HTTP_404_NOT_FOUND
        assert "Agent not found" in exc_info.value.detail

    def test_publish_unpublish_cycle(self, db_session: Session, test_workspace: int):
        """测试发布和取消发布的循环"""
        from packages.common.schemas.agent_config import AgentConfig

        service = AgentService(db_session)
        publish_service = PublishService(db_session)
        config = AgentConfig(
            name="Test Agent Config",
            description="Test Description",
            instructions="Test instructions",
        )
        agent_data = AgentCreate(
            name="Test Agent",
            description="Test Description",
            workspace_id=test_workspace,
            config=config,
        )
        created_agent = service.create_agent(agent_data)
        
        # 发布
        published = publish_service.publish_agent(created_agent.id, "1.0.0")
        assert published.status == AgentStatus.PUBLISHED
        
        # 取消发布
        unpublished = service.unpublish_agent(created_agent.id)
        assert unpublished.status == AgentStatus.DRAFT
        
        # 再次发布
        republished = publish_service.publish_agent(created_agent.id, "2.0.0")
        assert republished.status == AgentStatus.PUBLISHED
        assert republished.version == "2.0.0"

    # ========== 配置相关测试 ==========

    @pytest.fixture
    def sample_config(self):
        """创建示例用户配置（不包含LLM配置）"""
        from packages.common.schemas.agent_config import AgentConfig, ToolConfig

        return AgentConfig(
            name="Sample Agent",
            description="Sample Description",
            tools=[
                ToolConfig(
                    name="search",
                    type="api",
                    description="Search tool",
                    enabled=True,
                ),
                ToolConfig(
                    name="calculator",
                    type="function",
                    description="Calculator tool",
                    enabled=True,
                ),
            ],
            instructions="You are a helpful assistant.",
        )

    def test_create_agent_with_config(self, db_session: Session, test_workspace: int, sample_config):
        """测试创建带配置的智能体"""
        service = AgentService(db_session)
        agent_data = AgentCreate(
            name="Test Agent",
            description="Test Description",
            workspace_id=test_workspace,
            config=sample_config,
        )

        agent = service.create_agent(agent_data)

        assert agent.id is not None
        assert agent.config is not None
        assert isinstance(agent.config, dict)

        # 验证配置可以反序列化（只返回用户配置）
        loaded_config = service.get_agent_config(agent.id)
        assert loaded_config is not None
        assert len(loaded_config.tools) == 2
        assert loaded_config.instructions == "You are a helpful assistant."

    def test_system_config_auto_injected_on_create(self, db_session: Session, test_workspace: int):
        """测试创建智能体时系统配置自动注入"""
        from packages.common.config.config_manager import deserialize_full_config
        from packages.common.config.system_config import get_system_config
        from packages.common.schemas.agent_config import AgentConfig

        service = AgentService(db_session)
        user_config = AgentConfig(
            name="Test Agent Config",
            description="Test Description",
            instructions="Test instructions",
        )
        agent_data = AgentCreate(
            name="Test Agent",
            description="Test Description",
            workspace_id=test_workspace,
            config=user_config,
        )
        created_agent = service.create_agent(agent_data)

        # 验证完整配置包含系统配置
        full_config = service._deserialize_config(created_agent.config)
        assert full_config is not None
        assert full_config.system_config is not None
        assert full_config.system_config.llm is not None
        assert full_config.system_config.llm.provider == get_system_config().llm.provider
        assert full_config.system_config.enable_file_system is False

    def test_system_config_protected_on_update(self, db_session: Session, test_workspace: int):
        """测试更新智能体时系统配置被保护"""
        from packages.common.config.config_manager import deserialize_full_config, extract_system_config
        from packages.common.config.system_config import get_system_config
        from packages.common.schemas.agent_config import AgentConfig

        service = AgentService(db_session)
        user_config = AgentConfig(
            name="Test Agent Config",
            description="Test Description",
            instructions="Initial instructions",
        )
        agent_data = AgentCreate(
            name="Test Agent",
            description="Test Description",
            workspace_id=test_workspace,
            config=user_config,
        )
        created_agent = service.create_agent(agent_data)

        # 获取初始系统配置
        initial_full_config = service._deserialize_config(created_agent.config)
        initial_system_config = extract_system_config(initial_full_config)

        # 更新用户配置
        updated_user_config = AgentConfig(
            name="Test Agent Config",
            description="Test Description",
            instructions="Updated instructions",
        )
        update_data = AgentUpdate(config=updated_user_config)
        updated_agent = service.update_agent(created_agent.id, update_data)

        # 验证系统配置未被修改
        updated_full_config = service._deserialize_config(updated_agent.config)
        updated_system_config = extract_system_config(updated_full_config)
        assert updated_system_config.llm.provider == initial_system_config.llm.provider
        assert updated_system_config.enable_file_system == initial_system_config.enable_file_system

    def test_create_agent_with_invalid_config_empty_instructions(self, db_session: Session, test_workspace: int):
        """测试创建带无效配置的智能体（空指令）"""
        from packages.common.schemas.agent_config import AgentConfig

        service = AgentService(db_session)
        invalid_config = AgentConfig(
            name="Test Agent Config",
            description="Test Description",
            instructions="",  # 空字符串
        )

        agent_data = AgentCreate(
            name="Test Agent",
            description="Test Description",
            workspace_id=test_workspace,
            config=invalid_config,
        )

        with pytest.raises(ValueError) as exc_info:
            service.create_agent(agent_data)
        assert "Instructions cannot be empty" in str(exc_info.value)

    def test_create_agent_with_invalid_config_subagent_tool_not_found(
        self, db_session: Session, test_workspace: int
    ):
        """测试创建带无效配置的智能体（子智能体引用了不存在的工具）"""
        from packages.common.schemas.agent_config import AgentConfig, SubagentConfig, ToolConfig

        service = AgentService(db_session)
        invalid_config = AgentConfig(
            name="Test Agent Config",
            description="Test Description",
            tools=[
                ToolConfig(name="search", type="api", description="Search tool"),
            ],
            instructions="Test instructions",
            subagents=[
                SubagentConfig(
                    name="subagent1",
                    description="Subagent 1",
                    instructions="Subagent instructions",
                    tools=["search", "nonexistent_tool"],  # 引用了不存在的工具
                ),
            ],
        )

        agent_data = AgentCreate(
            name="Test Agent",
            description="Test Description",
            workspace_id=test_workspace,
            config=invalid_config,
        )

        with pytest.raises(ValueError) as exc_info:
            service.create_agent(agent_data)
        assert "Tool 'nonexistent_tool' not found in tools list" in str(exc_info.value)

    def test_update_agent_with_config(self, db_session: Session, test_workspace: int, sample_config):
        """测试更新智能体配置"""
        service = AgentService(db_session)
        agent_data = AgentCreate(
            name="Test Agent",
            description="Test Description",
            workspace_id=test_workspace,
        )
        created_agent = service.create_agent(agent_data)

        # 更新配置
        update_data = AgentUpdate(config=sample_config)
        updated_agent = service.update_agent(created_agent.id, update_data)

        assert updated_agent.config is not None
        loaded_config = service.get_agent_config(updated_agent.id)
        assert loaded_config is not None
        assert loaded_config.instructions == sample_config.instructions
        assert len(loaded_config.tools) == len(sample_config.tools)

    def test_update_agent_config_method(self, db_session: Session, test_workspace: int, sample_config):
        """测试使用 update_agent_config 方法更新配置"""
        service = AgentService(db_session)
        agent_data = AgentCreate(
            name="Test Agent",
            description="Test Description",
            workspace_id=test_workspace,
        )
        created_agent = service.create_agent(agent_data)

        # 使用 update_agent_config 更新配置
        updated_agent = service.update_agent_config(created_agent.id, sample_config)

        assert updated_agent.config is not None
        loaded_config = service.get_agent_config(updated_agent.id)
        assert loaded_config is not None
        assert len(loaded_config.tools) == 2
        assert loaded_config.instructions == sample_config.instructions

    def test_get_agent_config(self, db_session: Session, test_workspace: int, sample_config):
        """测试获取智能体配置"""
        service = AgentService(db_session)
        agent_data = AgentCreate(
            name="Test Agent",
            description="Test Description",
            workspace_id=test_workspace,
            config=sample_config,
        )
        created_agent = service.create_agent(agent_data)

        config = service.get_agent_config(created_agent.id)

        assert config is not None
        assert len(config.tools) == 2
        assert config.instructions == "You are a helpful assistant."

    def test_get_agent_config_not_found(self, db_session: Session, test_workspace: int):
        """测试获取不存在智能体的配置"""
        service = AgentService(db_session)

        with pytest.raises(HTTPException) as exc_info:
            service.get_agent_config(999)
        assert exc_info.value.status_code == status.HTTP_404_NOT_FOUND

    def test_get_agent_config_no_config(self, db_session: Session, test_workspace: int):
        """测试获取没有配置的智能体（现在会自动创建默认配置）"""
        service = AgentService(db_session)
        agent_data = AgentCreate(
            name="Test Agent",
            description="Test Description",
            workspace_id=test_workspace,
        )
        created_agent = service.create_agent(agent_data)

        config = service.get_agent_config(created_agent.id)

        # 现在即使不提供 config，也会自动创建默认配置
        assert config is not None
        assert config.name == "Test Agent"
        assert config.description == "Test Description"
        assert config.instructions == ""  # 默认配置的 instructions 是空的
        assert config.tools == []
        assert config.subagents == []

    def test_publish_agent_without_config(self, db_session: Session, test_workspace: int):
        """测试发布没有有效配置的智能体（应该失败，因为 instructions 为空）"""
        service = AgentService(db_session)
        publish_service = PublishService(db_session)
        agent_data = AgentCreate(
            name="Test Agent",
            description="Test Description",
            workspace_id=test_workspace,
        )
        created_agent = service.create_agent(agent_data)

        # 现在即使不提供 config，也会自动创建默认配置，但 instructions 是空的
        # 发布时会因为验证失败而抛出 HTTPException (400)
        with pytest.raises(HTTPException) as exc_info:
            publish_service.publish_agent(created_agent.id, "1.0.0")
        assert exc_info.value.status_code == status.HTTP_400_BAD_REQUEST
        assert "Instructions cannot be empty" in str(exc_info.value.detail)

    def test_publish_agent_with_config(self, db_session: Session, test_workspace: int, sample_config):
        """测试发布带配置的智能体"""
        service = AgentService(db_session)
        publish_service = PublishService(db_session)
        agent_data = AgentCreate(
            name="Test Agent",
            description="Test Description",
            workspace_id=test_workspace,
            config=sample_config,
        )
        created_agent = service.create_agent(agent_data)

        published_agent = publish_service.publish_agent(created_agent.id, "1.0.0")

        assert published_agent.status == AgentStatus.PUBLISHED
        assert published_agent.version == "1.0.0"
        assert published_agent.config is not None

    def test_deserialize_agent_config(self, db_session: Session, test_workspace: int, sample_config):
        """测试反序列化配置"""
        service = AgentService(db_session)
        agent_data = AgentCreate(
            name="Test Agent",
            description="Test Description",
            workspace_id=test_workspace,
            config=sample_config,
        )
        created_agent = service.create_agent(agent_data)

        # 获取原始配置字典
        config_dict = created_agent.config
        assert isinstance(config_dict, dict)

        # 反序列化（返回用户配置）
        deserialized_config = service.deserialize_agent_config(config_dict)
        assert deserialized_config is not None
        assert deserialized_config.instructions == sample_config.instructions
        assert len(deserialized_config.tools) == len(sample_config.tools)

    def test_deserialize_agent_config_none(self, db_session: Session):
        """测试反序列化 None 配置"""
        service = AgentService(db_session)

        result = service.deserialize_agent_config(None)
        assert result is None

    def test_config_with_subagents(self, db_session: Session, test_workspace: int):
        """测试带子智能体的配置"""
        from packages.common.schemas.agent_config import AgentConfig, SubagentConfig, ToolConfig

        service = AgentService(db_session)
        config_with_subagents = AgentConfig(
            name="Test Agent Config",
            description="Test Description",
            tools=[
                ToolConfig(name="search", type="api", description="Search tool"),
                ToolConfig(name="calculator", type="function", description="Calculator tool"),
            ],
            instructions="Main agent instructions",
            subagents=[
                SubagentConfig(
                    name="research_agent",
                    description="Research subagent",
                    instructions="Research instructions",
                    tools=["search"],
                ),
                SubagentConfig(
                    name="math_agent",
                    description="Math subagent",
                    instructions="Math instructions",
                    tools=["calculator"],
                ),
            ],
        )

        agent_data = AgentCreate(
            name="Test Agent",
            description="Test Description",
            workspace_id=test_workspace,
            config=config_with_subagents,
        )

        agent = service.create_agent(agent_data)
        loaded_config = service.get_agent_config(agent.id)

        assert loaded_config is not None
        assert len(loaded_config.subagents) == 2
        assert loaded_config.subagents[0].name == "research_agent"
        assert loaded_config.subagents[1].name == "math_agent"
        assert "search" in loaded_config.subagents[0].tools
        assert "calculator" in loaded_config.subagents[1].tools

    def test_config_serialization_roundtrip(self, db_session: Session, test_workspace: int, sample_config):
        """测试配置序列化和反序列化的往返"""
        from packages.common.config.config_manager import merge_configs
        from packages.common.config.system_config import get_system_config

        service = AgentService(db_session)

        # 合并用户配置和系统配置
        full_config = merge_configs(sample_config, get_system_config())

        # 序列化
        serialized = service._serialize_config(full_config)
        assert isinstance(serialized, dict)
        assert "user_config" in serialized
        assert "system_config" in serialized

        # 反序列化
        deserialized = service._deserialize_config(serialized)
        assert deserialized is not None
        assert deserialized.user_config.instructions == sample_config.instructions
        assert len(deserialized.user_config.tools) == len(sample_config.tools)
        assert deserialized.system_config.llm is not None

    def test_update_agent_config_invalid(self, db_session: Session, test_workspace: int):
        """测试更新无效配置（空指令）"""
        from packages.common.schemas.agent_config import AgentConfig

        service = AgentService(db_session)
        agent_data = AgentCreate(
            name="Test Agent",
            description="Test Description",
            workspace_id=test_workspace,
        )
        created_agent = service.create_agent(agent_data)

        invalid_config = AgentConfig(
            name="Test Agent Config",
            description="Test Description",
            instructions="",  # 无效：空指令
        )

        with pytest.raises(ValueError) as exc_info:
            service.update_agent_config(created_agent.id, invalid_config)
        assert "Instructions cannot be empty" in str(exc_info.value)
