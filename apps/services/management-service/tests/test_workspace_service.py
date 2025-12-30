import pytest
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from packages.common.models.workspace import Workspace
from packages.common.models.workspace_member import WorkspaceRole
from packages.common.repositories.workspace_member_repository import WorkspaceMemberRepository
from schemas.user import UserRegister
from schemas.workspace import WorkspaceCreate, WorkspaceUpdate
from services.user_service import UserService
from services.workspace_service import WorkspaceService


class TestWorkspaceService:
    """工作空间服务测试"""

    @pytest.fixture
    def test_user(self, db_session: Session) -> int:
        """创建测试用户"""
        user_service = UserService(db_session)
        user_data = UserRegister(
            username="testuser",
            email="test@example.com",
            nick_name="Test User",
            password="password123",
        )
        user = user_service.register_user(user_data)
        return user.id

    def test_create_workspace_success(self, db_session: Session, test_user: int):
        """测试成功创建工作空间"""
        service = WorkspaceService(db_session)
        workspace_data = WorkspaceCreate(
            name="Test Workspace",
            description="Test Description",
        )

        workspace = service.create_workspace(workspace_data, test_user)

        assert workspace.id is not None
        assert workspace.name == "Test Workspace"
        assert workspace.description == "Test Description"
        assert workspace.created_at is not None

        # 验证创建者自动被添加为OWNER成员
        member_repo = WorkspaceMemberRepository(db_session)
        member = member_repo.get_by_workspace_and_user(workspace.id, test_user)
        assert member is not None
        assert member.role == WorkspaceRole.OWNER
        assert member.workspace_id == workspace.id
        assert member.user_id == test_user

    def test_create_workspace_invalid_creator(self, db_session: Session):
        """测试使用不存在的用户创建工作空间"""
        service = WorkspaceService(db_session)
        workspace_data = WorkspaceCreate(
            name="Test Workspace",
            description="Test Description",
        )

        with pytest.raises(HTTPException) as exc_info:
            service.create_workspace(workspace_data, 999)  # 不存在的用户ID

        assert exc_info.value.status_code == status.HTTP_404_NOT_FOUND
        assert "User not found" in exc_info.value.detail

    def test_get_workspace_success(self, db_session: Session, test_user: int):
        """测试成功获取工作空间"""
        service = WorkspaceService(db_session)
        workspace_data = WorkspaceCreate(
            name="Test Workspace",
            description="Test Description",
        )
        created_workspace = service.create_workspace(workspace_data, test_user)

        workspace = service.get_workspace(created_workspace.id)

        assert workspace.id == created_workspace.id
        assert workspace.name == "Test Workspace"

    def test_get_workspace_not_found(self, db_session: Session):
        """测试获取不存在的工作空间"""
        service = WorkspaceService(db_session)

        with pytest.raises(HTTPException) as exc_info:
            service.get_workspace(999)

        assert exc_info.value.status_code == status.HTTP_404_NOT_FOUND
        assert "Workspace not found" in exc_info.value.detail

    def test_get_workspaces_empty(self, db_session: Session):
        """测试获取空工作空间列表"""
        service = WorkspaceService(db_session)

        workspaces = service.get_workspaces()

        assert len(workspaces) == 0

    def test_get_workspaces_by_user(self, db_session: Session, test_user: int):
        """测试按用户获取工作空间列表"""
        service = WorkspaceService(db_session)

        # 创建多个工作空间
        for i in range(3):
            workspace_data = WorkspaceCreate(
                name=f"Workspace {i}",
                description=f"Description {i}",
            )
            service.create_workspace(workspace_data, test_user)

        # 获取该用户的所有工作空间
        workspaces = service.get_workspaces(user_id=test_user)

        # 3个手动创建的工作空间 + 1个注册时自动创建的个人工作空间
        assert len(workspaces) == 4

    def test_get_workspaces_all(self, db_session: Session, test_user: int):
        """测试获取所有工作空间"""
        service = WorkspaceService(db_session)
        user_service = UserService(db_session)

        # 创建第二个用户
        user2_data = UserRegister(
            username="user2",
            email="user2@example.com",
            nick_name="User 2",
            password="password123",
        )
        user2 = user_service.register_user(user2_data)

        # 为两个用户创建工作空间
        for i in range(2):
            workspace_data = WorkspaceCreate(
                name=f"Workspace {i}",
                description=f"Description {i}",
            )
            service.create_workspace(workspace_data, test_user)

        workspace_data = WorkspaceCreate(
            name="User2 Workspace",
            description="User2 Description",
        )
        service.create_workspace(workspace_data, user2.id)

        # 获取所有工作空间
        workspaces = service.get_workspaces()

        # 2个test_user手动创建的工作空间 + 1个test_user自动创建的个人工作空间
        # + 1个user2手动创建的工作空间 + 1个user2自动创建的个人工作空间
        assert len(workspaces) == 5

    def test_get_workspaces_with_pagination(self, db_session: Session, test_user: int):
        """测试分页获取工作空间列表"""
        service = WorkspaceService(db_session)

        # 创建多个工作空间
        for i in range(5):
            workspace_data = WorkspaceCreate(
                name=f"Workspace {i}",
                description=f"Description {i}",
            )
            service.create_workspace(workspace_data, test_user)

        # 测试分页
        # 5个手动创建的工作空间 + 1个注册时自动创建的个人工作空间 = 6个
        workspaces = service.get_workspaces(user_id=test_user, skip=0, limit=3)
        assert len(workspaces) == 3

        workspaces = service.get_workspaces(user_id=test_user, skip=3, limit=3)
        # 剩余3个工作空间（6 - 3 = 3）
        assert len(workspaces) == 3

    def test_update_workspace_success(self, db_session: Session, test_user: int):
        """测试成功更新工作空间"""
        service = WorkspaceService(db_session)
        workspace_data = WorkspaceCreate(
            name="Test Workspace",
            description="Test Description",
        )
        created_workspace = service.create_workspace(workspace_data, test_user)

        update_data = WorkspaceUpdate(
            name="Updated Workspace",
            description="Updated Description",
        )

        updated_workspace = service.update_workspace(created_workspace.id, update_data)

        assert updated_workspace.name == "Updated Workspace"
        assert updated_workspace.description == "Updated Description"

    def test_update_workspace_partial(self, db_session: Session, test_user: int):
        """测试部分更新工作空间"""
        service = WorkspaceService(db_session)
        workspace_data = WorkspaceCreate(
            name="Test Workspace",
            description="Test Description",
        )
        created_workspace = service.create_workspace(workspace_data, test_user)

        update_data = WorkspaceUpdate(name="Updated Name")

        updated_workspace = service.update_workspace(created_workspace.id, update_data)

        assert updated_workspace.name == "Updated Name"
        assert updated_workspace.description == "Test Description"  # 未更新

    def test_update_workspace_not_found(self, db_session: Session):
        """测试更新不存在的工作空间"""
        service = WorkspaceService(db_session)
        update_data = WorkspaceUpdate(name="New Name")

        with pytest.raises(HTTPException) as exc_info:
            service.update_workspace(999, update_data)

        assert exc_info.value.status_code == status.HTTP_404_NOT_FOUND
        assert "Workspace not found" in exc_info.value.detail

    def test_delete_workspace_success(self, db_session: Session, test_user: int):
        """测试成功删除工作空间"""
        service = WorkspaceService(db_session)
        workspace_data = WorkspaceCreate(
            name="Test Workspace",
            description="Test Description",
        )
        created_workspace = service.create_workspace(workspace_data, test_user)

        result = service.delete_workspace(created_workspace.id)

        assert result is True

        # 验证工作空间已被删除
        with pytest.raises(HTTPException) as exc_info:
            service.get_workspace(created_workspace.id)

        assert exc_info.value.status_code == status.HTTP_404_NOT_FOUND

    def test_delete_workspace_not_found(self, db_session: Session):
        """测试删除不存在的工作空间"""
        service = WorkspaceService(db_session)

        with pytest.raises(HTTPException) as exc_info:
            service.delete_workspace(999)

        assert exc_info.value.status_code == status.HTTP_404_NOT_FOUND
        assert "Workspace not found" in exc_info.value.detail
