import pytest
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from core.security import verify_password
from packages.common.models.user import User
from schemas.user import UserLogin, UserRegister
from services.user_service import UserService


class TestUserService:
    """用户服务测试"""

    def test_register_user_success(self, db_session: Session):
        """测试成功注册用户"""
        service = UserService(db_session)
        user_data = UserRegister(
            username="testuser",
            email="test@example.com",
            nick_name="Test User",
            password="password123",
        )

        user = service.register_user(user_data)

        assert user.id is not None
        assert user.username == "testuser"
        assert user.email == "test@example.com"
        assert user.nick_name == "Test User"
        assert user.hashed_password is not None
        assert user.hashed_password != "password123"  # 密码应该被哈希
        assert verify_password("password123", user.hashed_password)  # 验证密码哈希
        assert user.created_at is not None
        assert user.updated_at is not None

    def test_register_user_duplicate_username(self, db_session: Session):
        """测试注册重复用户名的用户"""
        service = UserService(db_session)
        user_data = UserRegister(
            username="testuser",
            email="test@example.com",
            nick_name="Test User",
            password="password123",
        )
        service.register_user(user_data)

        # 尝试注册相同用户名的用户
        duplicate_data = UserRegister(
            username="testuser",
            email="another@example.com",
            nick_name="Another User",
            password="password456",
        )

        with pytest.raises(HTTPException) as exc_info:
            service.register_user(duplicate_data)

        assert exc_info.value.status_code == status.HTTP_400_BAD_REQUEST
        assert "Username already exists" in exc_info.value.detail

    def test_register_user_duplicate_email(self, db_session: Session):
        """测试注册重复邮箱的用户"""
        service = UserService(db_session)
        user_data = UserRegister(
            username="testuser",
            email="test@example.com",
            nick_name="Test User",
            password="password123",
        )
        service.register_user(user_data)

        # 尝试注册相同邮箱的用户
        duplicate_data = UserRegister(
            username="anotheruser",
            email="test@example.com",
            nick_name="Another User",
            password="password456",
        )

        with pytest.raises(HTTPException) as exc_info:
            service.register_user(duplicate_data)

        assert exc_info.value.status_code == status.HTTP_400_BAD_REQUEST
        assert "Email already exists" in exc_info.value.detail

    def test_authenticate_user_success(self, db_session: Session):
        """测试成功认证用户"""
        service = UserService(db_session)
        user_data = UserRegister(
            username="testuser",
            email="test@example.com",
            nick_name="Test User",
            password="password123",
        )
        created_user = service.register_user(user_data)

        # 使用正确的密码认证
        authenticated_user = service.authenticate_user("testuser", "password123")

        assert authenticated_user is not None
        assert authenticated_user.id == created_user.id
        assert authenticated_user.username == "testuser"

    def test_authenticate_user_wrong_password(self, db_session: Session):
        """测试使用错误密码认证"""
        service = UserService(db_session)
        user_data = UserRegister(
            username="testuser",
            email="test@example.com",
            nick_name="Test User",
            password="password123",
        )
        service.register_user(user_data)

        # 使用错误的密码认证
        authenticated_user = service.authenticate_user("testuser", "wrongpassword")

        assert authenticated_user is None

    def test_authenticate_user_not_found(self, db_session: Session):
        """测试认证不存在的用户"""
        service = UserService(db_session)

        authenticated_user = service.authenticate_user("nonexistent", "password123")

        assert authenticated_user is None

    def test_get_user_by_id_success(self, db_session: Session):
        """测试成功根据ID获取用户"""
        service = UserService(db_session)
        user_data = UserRegister(
            username="testuser",
            email="test@example.com",
            nick_name="Test User",
            password="password123",
        )
        created_user = service.register_user(user_data)

        user = service.get_user_by_id(created_user.id)

        assert user is not None
        assert user.id == created_user.id
        assert user.username == "testuser"

    def test_get_user_by_id_not_found(self, db_session: Session):
        """测试获取不存在的用户"""
        service = UserService(db_session)

        user = service.get_user_by_id(999)

        assert user is None
