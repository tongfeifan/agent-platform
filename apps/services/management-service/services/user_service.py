from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from core.security import get_password_hash, verify_password
from packages.common.models.user import User
from packages.common.repositories.user_repository import UserRepository
from packages.common.auth.user_mapping import get_or_create_user_by_cloudbase
from schemas.user import UserRegister, UserProfileUpdate
from services.base import BaseService


class UserService(BaseService[UserRepository]):
    """用户服务"""

    def __init__(self, db: Session):
        repository = UserRepository(db)
        super().__init__(repository)
        self.db = db

    def register_user(self, user_data: UserRegister) -> User:
        """注册用户"""
        # 检查用户名是否已存在
        if self.repository.get_by_username(user_data.username):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already exists",
            )

        # 检查邮箱是否已存在（如果提供了邮箱）
        if user_data.email and self.repository.get_by_email(user_data.email):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already exists",
            )

        # 创建用户数据，密码需要哈希
        user_dict = user_data.model_dump()
        password = user_dict.pop("password")
        user_dict["hashed_password"] = get_password_hash(password)

        user = self.repository.create(**user_dict)

        # 自动为用户创建个人工作空间
        # 使用延迟导入避免循环导入
        from schemas.workspace import WorkspaceCreate
        from services.workspace_service import WorkspaceService

        workspace_service = WorkspaceService(self.db)
        workspace_data = WorkspaceCreate(
            name=f"{user_data.nick_name}'s Personal Workspace",
            description="Personal Workspace",
            is_personal=True,
        )
        workspace_service.create_workspace(workspace_data, user.id)

        return user

    def authenticate_user(self, username: str, password: str) -> Optional[User]:
        """验证用户登录"""
        user = self.repository.get_by_username(username)
        if not user:
            return None
        if not verify_password(password, user.hashed_password):
            return None
        return user

    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """根据ID获取用户"""
        return self.repository.get(user_id)

    def get_or_create_user_by_cloudbase_uid(
        self,
        cloudbase_uid: str,
        email: Optional[str] = None,
        phone_number: Optional[str] = None,
        nick_name: Optional[str] = None,
    ) -> User:
        return get_or_create_user_by_cloudbase(
            self.db,
            cloudbase_uid=cloudbase_uid,
            email=email,
            phone_number=phone_number,
            nick_name=nick_name,
        )

    def update_profile(self, user_id: int, profile_data: UserProfileUpdate) -> User:
        """更新用户个人资料"""
        update_data = profile_data.model_dump(exclude_unset=True)
        updated_user = self.repository.update(user_id, **update_data)
        if not updated_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )
        return updated_user
