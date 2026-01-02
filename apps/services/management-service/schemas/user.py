from datetime import datetime
from typing import Optional

from packages.common.schemas.base import BaseSchema


class UserBase(BaseSchema):
    """用户基础 Schema"""

    username: str
    email: Optional[str] = None
    nick_name: str


class UserRegister(UserBase):
    """用户注册请求 Schema"""

    password: str


class UserLogin(BaseSchema):
    """用户登录请求 Schema"""

    username: str
    password: str


class UserResponse(UserBase):
    """用户响应 Schema"""

    id: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class UserBriefResponse(BaseSchema):
    """用户简要信息（用于嵌套展示）"""

    id: int
    nick_name: str

    model_config = {"from_attributes": True}


class TokenResponse(BaseSchema):
    """Token响应 Schema"""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse
