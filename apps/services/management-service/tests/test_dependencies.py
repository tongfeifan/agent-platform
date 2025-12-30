from fastapi import Request

from api.dependencies import get_current_user
from schemas.user import UserRegister
from services.user_service import UserService


def test_get_current_user_loads_user_from_db_session(db_session):
    service = UserService(db_session)
    user = service.register_user(
        UserRegister(username="dep_user", email="dep_user@example.com", nick_name="Dep User", password="password123")
    )

    request = Request(scope={"type": "http"})
    request.state.user_id = user.id

    loaded_user = get_current_user(request, db_session)
    assert loaded_user.id == user.id
    assert loaded_user.username == user.username


