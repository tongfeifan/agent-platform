import pytest
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from packages.common.models.workspace import Workspace
from packages.common.models.workspace_member import WorkspaceMember, WorkspaceRole
from schemas.user import UserRegister
from schemas.workspace import WorkspaceCreate
from services.permission_service import PermissionService
from services.user_service import UserService
from services.workspace_service import WorkspaceService


class TestPermissionService:
    """权限服务测试"""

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

    @pytest.fixture
    def test_user2(self, db_session: Session) -> int:
        """创建第二个测试用户"""
        user_service = UserService(db_session)
        user_data = UserRegister(
            username="testuser2",
            email="test2@example.com",
            nick_name="Test User 2",
            password="password123",
        )
        user = user_service.register_user(user_data)
        return user.id

    @pytest.fixture
    def test_workspace(self, db_session: Session, test_user: int) -> int:
        """创建测试工作空间"""
        workspace_service = WorkspaceService(db_session)
        workspace_data = WorkspaceCreate(
            name="Test Workspace",
            description="Test Description",
        )
        workspace = workspace_service.create_workspace(workspace_data, test_user)
        return workspace.id

    def test_get_user_role_owner(self, db_session: Session, test_user: int, test_workspace: int):
        """测试获取OWNER角色"""
        service = PermissionService(db_session)
        role = service.get_user_role(test_workspace, test_user)

        assert role == WorkspaceRole.OWNER

    def test_get_user_role_none(self, db_session: Session, test_user2: int, test_workspace: int):
        """测试获取不存在的用户角色"""
        service = PermissionService(db_session)
        role = service.get_user_role(test_workspace, test_user2)

        assert role is None

    def test_grant_permission_success(self, db_session: Session, test_user: int, test_user2: int, test_workspace: int):
        """测试成功授予权限"""
        service = PermissionService(db_session)

        member = service.grant_permission(test_workspace, test_user2, WorkspaceRole.DEVELOPER, test_user)

        assert member is not None
        assert member.workspace_id == test_workspace
        assert member.user_id == test_user2
        assert member.role == WorkspaceRole.DEVELOPER

        # 验证角色已更新
        role = service.get_user_role(test_workspace, test_user2)
        assert role == WorkspaceRole.DEVELOPER

    def test_grant_permission_update_existing(self, db_session: Session, test_user: int, test_user2: int, test_workspace: int):
        """测试更新已存在的权限"""
        service = PermissionService(db_session)

        # 先授予DEVELOPER权限
        service.grant_permission(test_workspace, test_user2, WorkspaceRole.DEVELOPER, test_user)

        # 更新为VIEWER权限
        member = service.grant_permission(test_workspace, test_user2, WorkspaceRole.VIEWER, test_user)

        assert member.role == WorkspaceRole.VIEWER

    def test_grant_permission_not_owner(self, db_session: Session, test_user: int, test_user2: int, test_workspace: int):
        """测试非OWNER用户尝试授予权限"""
        service = PermissionService(db_session)

        # 先授予test_user2 DEVELOPER权限
        service.grant_permission(test_workspace, test_user2, WorkspaceRole.DEVELOPER, test_user)

        # test_user2尝试授予权限（应该失败）
        with pytest.raises(HTTPException) as exc_info:
            service.grant_permission(test_workspace, test_user2, WorkspaceRole.VIEWER, test_user2)

        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN

    def test_revoke_permission_success(self, db_session: Session, test_user: int, test_user2: int, test_workspace: int):
        """测试成功收回权限"""
        service = PermissionService(db_session)

        # 先授予权限
        service.grant_permission(test_workspace, test_user2, WorkspaceRole.DEVELOPER, test_user)

        # 收回权限
        result = service.revoke_permission(test_workspace, test_user2, test_user)

        assert result is True

        # 验证权限已被收回
        role = service.get_user_role(test_workspace, test_user2)
        assert role is None

    def test_revoke_permission_not_owner(self, db_session: Session, test_user: int, test_user2: int, test_workspace: int):
        """测试非OWNER用户尝试收回权限"""
        service = PermissionService(db_session)

        # 先授予test_user2 DEVELOPER权限
        service.grant_permission(test_workspace, test_user2, WorkspaceRole.DEVELOPER, test_user)

        # test_user2尝试收回自己的权限（应该失败）
        with pytest.raises(HTTPException) as exc_info:
            service.revoke_permission(test_workspace, test_user2, test_user2)

        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN

    def test_revoke_permission_owner(self, db_session: Session, test_user: int, test_workspace: int):
        """测试尝试收回OWNER的权限（应该失败）"""
        service = PermissionService(db_session)

        with pytest.raises(HTTPException) as exc_info:
            service.revoke_permission(test_workspace, test_user, test_user)

        assert exc_info.value.status_code == status.HTTP_400_BAD_REQUEST
        assert "Cannot revoke permission from workspace owner" in exc_info.value.detail

    def test_check_permission_viewer_success(self, db_session: Session, test_user: int, test_user2: int, test_workspace: int):
        """测试检查VIEWER权限"""
        service = PermissionService(db_session)

        # OWNER应该有VIEWER权限
        role = service.check_permission(test_workspace, test_user, WorkspaceRole.VIEWER)

        assert role == WorkspaceRole.OWNER

    def test_check_permission_developer_success(self, db_session: Session, test_user: int, test_user2: int, test_workspace: int):
        """测试检查DEVELOPER权限"""
        service = PermissionService(db_session)

        # 授予DEVELOPER权限
        service.grant_permission(test_workspace, test_user2, WorkspaceRole.DEVELOPER, test_user)

        # DEVELOPER应该有DEVELOPER权限
        role = service.check_permission(test_workspace, test_user2, WorkspaceRole.DEVELOPER)

        assert role == WorkspaceRole.DEVELOPER

    def test_check_permission_developer_can_read(self, db_session: Session, test_user: int, test_user2: int, test_workspace: int):
        """测试DEVELOPER可以读（VIEWER权限）"""
        service = PermissionService(db_session)

        # 授予DEVELOPER权限
        service.grant_permission(test_workspace, test_user2, WorkspaceRole.DEVELOPER, test_user)

        # DEVELOPER应该有VIEWER权限（更高权限）
        role = service.check_permission(test_workspace, test_user2, WorkspaceRole.VIEWER)

        assert role == WorkspaceRole.DEVELOPER

    def test_check_permission_viewer_cannot_write(self, db_session: Session, test_user: int, test_user2: int, test_workspace: int):
        """测试VIEWER不能写（DEVELOPER权限）"""
        service = PermissionService(db_session)

        # 授予VIEWER权限
        service.grant_permission(test_workspace, test_user2, WorkspaceRole.VIEWER, test_user)

        # VIEWER不应该有DEVELOPER权限
        with pytest.raises(HTTPException) as exc_info:
            service.check_permission(test_workspace, test_user2, WorkspaceRole.DEVELOPER)

        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN

    def test_check_permission_viewer_cannot_delete(self, db_session: Session, test_user: int, test_user2: int, test_workspace: int):
        """测试VIEWER不能删除（OWNER权限）"""
        service = PermissionService(db_session)

        # 授予VIEWER权限
        service.grant_permission(test_workspace, test_user2, WorkspaceRole.VIEWER, test_user)

        # VIEWER不应该有OWNER权限
        with pytest.raises(HTTPException) as exc_info:
            service.check_permission(test_workspace, test_user2, WorkspaceRole.OWNER)

        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN

    def test_check_permission_developer_cannot_delete(self, db_session: Session, test_user: int, test_user2: int, test_workspace: int):
        """测试DEVELOPER不能删除（OWNER权限）"""
        service = PermissionService(db_session)

        # 授予DEVELOPER权限
        service.grant_permission(test_workspace, test_user2, WorkspaceRole.DEVELOPER, test_user)

        # DEVELOPER不应该有OWNER权限
        with pytest.raises(HTTPException) as exc_info:
            service.check_permission(test_workspace, test_user2, WorkspaceRole.OWNER)

        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN

    def test_check_permission_no_permission(self, db_session: Session, test_user2: int, test_workspace: int):
        """测试没有权限的用户"""
        service = PermissionService(db_session)

        with pytest.raises(HTTPException) as exc_info:
            service.check_permission(test_workspace, test_user2, WorkspaceRole.VIEWER)

        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN

    def test_get_workspace_members_success(self, db_session: Session, test_user: int, test_user2: int, test_workspace: int):
        """测试获取工作空间成员列表"""
        service = PermissionService(db_session)

        # 授予权限
        service.grant_permission(test_workspace, test_user2, WorkspaceRole.DEVELOPER, test_user)

        # 获取成员列表
        members = service.get_workspace_members(test_workspace, test_user)

        # 应该包含OWNER（test_user）和新添加的成员（test_user2）
        assert len(members) == 2
        # 找到新添加的成员
        developer_member = next((m for m in members if m.user_id == test_user2), None)
        assert developer_member is not None
        assert developer_member.role == WorkspaceRole.DEVELOPER

    def test_get_workspace_members_no_permission(self, db_session: Session, test_user2: int, test_workspace: int):
        """测试没有权限的用户获取成员列表"""
        service = PermissionService(db_session)

        with pytest.raises(HTTPException) as exc_info:
            service.get_workspace_members(test_workspace, test_user2)

        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN

    def test_grant_permission_personal_workspace(self, db_session: Session, test_user: int, test_user2: int):
        """测试个人工作空间不能添加成员"""
        service = PermissionService(db_session)
        workspace_service = WorkspaceService(db_session)
        
        # 获取注册时自动创建的个人工作空间
        # test_user 注册时会自动创建一个个人工作空间
        workspaces = workspace_service.get_workspaces(user_id=test_user)
        personal_workspace = next((w for w in workspaces if w.is_personal), None)
        
        assert personal_workspace is not None, "Personal workspace should be created on registration"
        assert personal_workspace.is_personal is True, "Workspace should be marked as personal"

        # 尝试添加成员到个人工作空间（应该失败）
        with pytest.raises(HTTPException) as exc_info:
            service.grant_permission(personal_workspace.id, test_user2, WorkspaceRole.DEVELOPER, test_user)

        assert exc_info.value.status_code == status.HTTP_400_BAD_REQUEST
        assert "Cannot add members to personal workspace" in exc_info.value.detail

    def test_revoke_permission_personal_workspace(self, db_session: Session, test_user: int):
        """测试个人工作空间不能移除成员"""
        service = PermissionService(db_session)
        workspace_service = WorkspaceService(db_session)
        
        # 获取注册时自动创建的个人工作空间
        workspaces = workspace_service.get_workspaces(user_id=test_user)
        personal_workspace = next((w for w in workspaces if w.is_personal), None)
        
        assert personal_workspace is not None, "Personal workspace should be created on registration"

        # 尝试移除成员（虽然个人工作空间不应该有其他成员，但测试应该失败）
        # 由于个人工作空间只有OWNER，我们尝试移除一个不存在的用户
        # 但首先应该检查是否是个人工作空间
        with pytest.raises(HTTPException) as exc_info:
            service.revoke_permission(personal_workspace.id, 999, test_user)

        assert exc_info.value.status_code == status.HTTP_400_BAD_REQUEST
        assert "Cannot revoke members from personal workspace" in exc_info.value.detail

