from typing import Optional

from sqlalchemy.orm import Session

from packages.common.models.user import User
from packages.common.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    """用户 Repository"""

    def __init__(self, db: Session):
        super().__init__(User, db)

    def get_by_username(self, username: str) -> Optional[User]:
        """根据用户名获取用户"""
        return self.db.query(self.model).filter(self.model.username == username).first()

    def get_by_email(self, email: str) -> Optional[User]:
        """根据邮箱获取用户"""
        return self.db.query(self.model).filter(self.model.email == email).first()

    def get_by_phone_number(self, phone_number: str) -> Optional[User]:
        """根据手机号获取用户"""
        return self.db.query(self.model).filter(self.model.phone_number == phone_number).first()

    def get_by_cloudbase_uid(self, cloudbase_uid: str) -> Optional[User]:
        """根据 CloudBase uid 获取用户"""
        return self.db.query(self.model).filter(self.model.cloudbase_uid == cloudbase_uid).first()
