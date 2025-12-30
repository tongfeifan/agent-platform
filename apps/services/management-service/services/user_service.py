from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from core.security import get_password_hash, verify_password
from packages.common.models.user import User
from packages.common.repositories.user_repository import UserRepository
from schemas.user import UserRegister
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
        """
        根据 CloudBase uid 获取或创建用户
        
        Args:
            cloudbase_uid: CloudBase 用户 ID
            email: 用户邮箱（可选）
            phone_number: 用户手机号（可选）
            nick_name: 用户昵称（可选）
            
        Returns:
            User: 用户对象
        """
        # 先尝试通过 cloudbase_uid 查找
        user = self.repository.get_by_cloudbase_uid(cloudbase_uid)
        if user:
            # 用户已存在，如果提供了新的 nick_name 则更新
            if nick_name and user.nick_name != nick_name:
                user.nick_name = nick_name
                self.db.commit()
                self.db.refresh(user)
            return user
        
        # 用户不存在，创建新用户
        # 生成用户名（使用邮箱或手机号或 uid）
        if email:
            username = email.split("@")[0]
        elif phone_number:
            # 取空格之后的部分（去掉国家码）
            parts = phone_number.split(" ", 1)
            if len(parts) > 1:
                username = parts[1].replace("-", "")
            else:
                # 如果没有空格，则去除所有非数字字符
                username = phone_number.replace("+", "").replace(" ", "").replace("-", "")
        else:
            username = f"user_{cloudbase_uid[:8]}"
        
        # 确保用户名唯一
        base_username = username
        counter = 1
        while self.repository.get_by_username(username):
            username = f"{base_username}_{counter}"
            counter += 1
        
        # 确保邮箱唯一（如果提供了）
        if email and self.repository.get_by_email(email):
            # 如果邮箱已存在，使用该用户
            existing_user = self.repository.get_by_email(email)
            if existing_user:
                # 更新 cloudbase_uid 和 nick_name
                existing_user.cloudbase_uid = cloudbase_uid
                if nick_name:
                    existing_user.nick_name = nick_name
                self.db.commit()
                self.db.refresh(existing_user)
                return existing_user
        
        # 确定 nick_name（如果未提供则使用 username）
        user_nick_name = nick_name or username
        
        # 创建新用户（email 如果为空则不设置，允许为 None）
        user_email = email
        user = self.repository.create(
            username=username,
            email=user_email,
            cloudbase_uid=cloudbase_uid,
            nick_name=user_nick_name,
            hashed_password=None,  # 不再使用密码
        )
        
        # 自动为用户创建个人工作空间，使用 nick_name 作为前缀
        from schemas.workspace import WorkspaceCreate
        from services.workspace_service import WorkspaceService
        
        workspace_service = WorkspaceService(self.db)
        workspace_data = WorkspaceCreate(
            name=f"{user_nick_name}'s Personal Workspace",
            description="Personal Workspace",
            is_personal=True,
        )
        workspace_service.create_workspace(workspace_data, user.id)
        
        return user

