import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.dependencies import get_db
from api.middleware import AuthMiddleware
from api.routers.agents import router as agents_router
from packages.common.repositories.chat_message_repository import ChatMessageRepository


@pytest.fixture
def app(db_session) -> FastAPI:
    app = FastAPI()
    app.add_middleware(AuthMiddleware)
    app.include_router(agents_router, prefix="/api/runtime")

    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    return app


def test_threads_and_history_are_isolated_by_user(app, db_session, test_agent, monkeypatch):
    # Make uid == token for easy multi-user testing.
    monkeypatch.setattr(
        "api.middleware.verify_access_token",
        lambda token: type("CloudBaseUserInfoStub", (), {"uid": token})(),
    )

    repo = ChatMessageRepository(db_session)
    repo.create_user_message(test_agent.id, "u1", "t1", "hello-u1", mode="published")
    repo.create_user_message(test_agent.id, "u2", "t2", "hello-u2", mode="published")

    client = TestClient(app)

    r1 = client.get(
        f"/api/runtime/agents/{test_agent.id}/threads?mode=published",
        headers={"Authorization": "Bearer u1"},
    )
    assert r1.status_code == 200
    assert [t["thread_id"] for t in r1.json()["threads"]] == ["t1"]

    r2 = client.get(
        f"/api/runtime/agents/{test_agent.id}/threads?mode=published",
        headers={"Authorization": "Bearer u2"},
    )
    assert r2.status_code == 200
    assert [t["thread_id"] for t in r2.json()["threads"]] == ["t2"]

    # u1 should not see u2 history.
    h = client.get(
        f"/api/runtime/agents/{test_agent.id}/chathistory?mode=published&thread_id=t2",
        headers={"Authorization": "Bearer u1"},
    )
    assert h.status_code == 200
    assert h.json()["messages"] == []


def test_history_can_claim_unowned_messages(app, db_session, test_agent, monkeypatch):
    # Make uid == token for easy testing.
    monkeypatch.setattr(
        "api.middleware.verify_access_token",
        lambda token: type("CloudBaseUserInfoStub", (), {"uid": token})(),
    )

    repo = ChatMessageRepository(db_session)
    # Simulate legacy/abnormal rows written without user_id.
    repo.create(
        agent_id=test_agent.id,
        user_id=None,
        thread_id="t-unowned",
        role="user",
        content={"text": "hello-unowned"},
        mode="debug",
        thread_id_fk=None,
    )

    client = TestClient(app)

    r = client.get(
        f"/api/runtime/agents/{test_agent.id}/chathistory?mode=debug&thread_id=t-unowned",
        headers={"Authorization": "Bearer u1"},
    )
    assert r.status_code == 200
    assert r.json()["messages"] == [{"role": "user", "content": {"text": "hello-unowned"}}]

    # After claim, other users should not see it.
    r2 = client.get(
        f"/api/runtime/agents/{test_agent.id}/chathistory?mode=debug&thread_id=t-unowned",
        headers={"Authorization": "Bearer u2"},
    )
    assert r2.status_code == 200
    assert r2.json()["messages"] == []
