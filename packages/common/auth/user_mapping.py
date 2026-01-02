import re
from typing import Optional

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from packages.common.models.user import User
from packages.common.models.workspace import Workspace
from packages.common.models.workspace_member import WorkspaceMember, WorkspaceRole
from packages.common.repositories.user_repository import UserRepository


def normalize_phone_number(phone_number: str | None) -> str | None:
    if not phone_number:
        return None
    normalized = re.sub(r"\D", "", phone_number)
    return normalized or None


def ensure_personal_workspace(db: Session, *, user: User) -> None:
    existing = (
        db.query(Workspace)
        .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
        .filter(WorkspaceMember.user_id == user.id, Workspace.is_personal.is_(True))
        .first()
    )
    if existing:
        return

    workspace = Workspace(
        name=f"{user.nick_name}'s Personal Workspace",
        description="Personal Workspace",
        is_personal=True,
    )
    db.add(workspace)
    db.flush()

    membership = WorkspaceMember(
        workspace_id=workspace.id,
        user_id=user.id,
        role=WorkspaceRole.OWNER,
    )
    db.add(membership)
    db.commit()


def get_or_create_user_by_cloudbase(
    db: Session,
    *,
    cloudbase_uid: str,
    email: Optional[str] = None,
    phone_number: Optional[str] = None,
    nick_name: Optional[str] = None,
) -> User:
    user_repo = UserRepository(db)

    normalized_phone_number = normalize_phone_number(phone_number)

    user = user_repo.get_by_cloudbase_uid(cloudbase_uid)
    if user:
        if normalized_phone_number and user.phone_number != normalized_phone_number:
            user.phone_number = normalized_phone_number
        if nick_name and user.nick_name != nick_name:
            user.nick_name = nick_name
        if db.is_modified(user):
            db.commit()
            db.refresh(user)
        ensure_personal_workspace(db, user=user)
        return user

    if normalized_phone_number:
        existing_user = user_repo.get_by_phone_number(normalized_phone_number)
        if existing_user:
            if existing_user.cloudbase_uid != cloudbase_uid:
                existing_user.cloudbase_uid = cloudbase_uid
            if nick_name and existing_user.nick_name != nick_name:
                existing_user.nick_name = nick_name
            if existing_user.phone_number != normalized_phone_number:
                existing_user.phone_number = normalized_phone_number
            if db.is_modified(existing_user):
                db.commit()
                db.refresh(existing_user)
            ensure_personal_workspace(db, user=existing_user)
            return existing_user

    if email:
        existing_by_email = user_repo.get_by_email(email)
        if existing_by_email:
            if existing_by_email.cloudbase_uid != cloudbase_uid:
                existing_by_email.cloudbase_uid = cloudbase_uid
            if normalized_phone_number and existing_by_email.phone_number != normalized_phone_number:
                existing_by_email.phone_number = normalized_phone_number
            if nick_name and existing_by_email.nick_name != nick_name:
                existing_by_email.nick_name = nick_name
            if db.is_modified(existing_by_email):
                db.commit()
                db.refresh(existing_by_email)
            ensure_personal_workspace(db, user=existing_by_email)
            return existing_by_email

    if email:
        username = email.split("@")[0]
    elif normalized_phone_number:
        username = normalized_phone_number
    else:
        username = f"user_{cloudbase_uid[:8]}"

    base_username = username
    counter = 1
    while user_repo.get_by_username(username):
        username = f"{base_username}_{counter}"
        counter += 1

    user_nick_name = nick_name or username

    try:
        user = user_repo.create(
            username=username,
            email=email,
            phone_number=normalized_phone_number,
            cloudbase_uid=cloudbase_uid,
            nick_name=user_nick_name,
            hashed_password=None,
        )
        ensure_personal_workspace(db, user=user)
        return user
    except IntegrityError:
        db.rollback()
        user = user_repo.get_by_cloudbase_uid(cloudbase_uid)
        if user:
            ensure_personal_workspace(db, user=user)
            return user
        if normalized_phone_number:
            user = user_repo.get_by_phone_number(normalized_phone_number)
            if user:
                ensure_personal_workspace(db, user=user)
                return user
        raise

