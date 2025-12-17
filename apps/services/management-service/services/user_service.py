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

    def register_user(self, user_data: UserRegister) -> User:
        """注册用户"""
        # 检查用户名是否已存在
        if self.repository.get_by_username(user_data.username):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already exists",
            )

        # 检查邮箱是否已存在
        if self.repository.get_by_email(user_data.email):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already exists",
            )

        # 创建用户数据，密码需要哈希
        user_dict = user_data.model_dump()
        password = user_dict.pop("password")
        user_dict["hashed_password"] = get_password_hash(password)

        return self.repository.create(**user_dict)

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

