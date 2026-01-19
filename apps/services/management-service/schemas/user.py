from datetime import datetime
from typing import Optional, List, Dict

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
    
    # 个人主页字段
    avatar_url: Optional[str] = None
    positioning: Optional[str] = None
    bio: Optional[str] = None
    expertise_tags: Optional[List[str]] = None
    external_links: Optional[List[Dict[str, str]]] = None

    model_config = {"from_attributes": True}


class UserBriefResponse(BaseSchema):
    """用户简要信息（用于嵌套展示）"""

    id: int
    nick_name: str
    avatar_url: Optional[str] = None

    model_config = {"from_attributes": True}


class TokenResponse(BaseSchema):
    """Token响应 Schema"""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class UserProfileUpdate(BaseSchema):
    """用户个人资料更新 Schema"""
    
    nick_name: Optional[str] = None
    avatar_url: Optional[str] = None
    positioning: Optional[str] = None
    bio: Optional[str] = None
    expertise_tags: Optional[List[str]] = None
    external_links: Optional[List[Dict[str, str]]] = None
