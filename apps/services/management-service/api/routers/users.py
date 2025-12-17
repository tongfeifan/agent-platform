from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from api.dependencies import get_current_user, get_db
from core.security import ACCESS_TOKEN_EXPIRE_MINUTES, create_access_token
from packages.common.models.user import User
from packages.common.repositories.user_repository import UserRepository
from schemas.user import TokenResponse, UserLogin, UserRegister, UserResponse
from services.user_service import UserService

router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=201)
async def register(
    user_data: UserRegister,
    db: Session = Depends(get_db),
) -> UserResponse:
    """用户注册"""
    service = UserService(db)
    user = service.register_user(user_data)
    return UserResponse.model_validate(user)


@router.post("/login", response_model=TokenResponse)
async def login(
    login_data: UserLogin,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """用户登录"""
    service = UserService(db)
    user = service.authenticate_user(login_data.username, login_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 创建访问令牌
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": str(user.id)}, expires_delta=access_token_expires
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    request: Request,
) -> UserResponse:
    """获取当前已登录的用户信息"""
    current_user = get_current_user(request)
    return UserResponse.model_validate(current_user)


@router.get("/by-username", response_model=UserResponse)
async def get_user_by_username(
    username: str = Query(..., description="用户名"),
    db: Session = Depends(get_db),
) -> UserResponse:
    """通过用户名查找用户"""
    repository = UserRepository(db)
    user = repository.get_by_username(username)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return UserResponse.model_validate(user)

