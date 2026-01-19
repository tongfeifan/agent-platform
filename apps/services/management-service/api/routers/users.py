from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from api.dependencies import get_current_user, get_db
from packages.common.models.user import User
from packages.common.repositories.user_repository import UserRepository
from schemas.user import UserResponse, UserProfileUpdate
from services.user_service import UserService

router = APIRouter()


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    """获取当前已登录的用户信息"""
    return UserResponse.model_validate(current_user)


@router.put("/me/profile", response_model=UserResponse)
async def update_current_user_profile(
    profile_data: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserResponse:
    """更新当前用户的个人资料"""
    service = UserService(db)
    updated_user = service.update_profile(current_user.id, profile_data)
    return UserResponse.model_validate(updated_user)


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
