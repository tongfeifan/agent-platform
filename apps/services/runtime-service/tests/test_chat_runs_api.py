import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.dependencies import get_db
from api.middleware import AuthMiddleware
from api.routers.agents import router as agents_router
from packages.common.auth.user_mapping import get_or_create_user_by_cloudbase
from packages.common.repositories.chat_run_event_repository import ChatRunEventRepository
from packages.common.repositories.chat_run_repository import ChatRunRepository


def _authed_client(app: FastAPI) -> TestClient:
    return TestClient(app)


@pytest.fixture
def app(db_session) -> FastAPI:
    app = FastAPI()
    app.add_middleware(AuthMiddleware)
    app.include_router(agents_router, prefix="/api/runtime")

    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    return app


def test_chat_run_create_requires_auth(app):
    client = _authed_client(app)
    resp = client.post("/api/runtime/agents/1/chat/runs", json={"thread_id": "t1", "message": "hi"})
    assert resp.status_code == 401


def test_chat_run_create_and_stream_events(app, db_session, test_agent, monkeypatch):
    # Avoid starting background worker in unit tests (it uses global SessionLocal).
    async def _noop_start_chat_run(_run_id: int) -> None:
        return None

    monkeypatch.setattr("api.routers.agents.start_chat_run", _noop_start_chat_run)
    # Make uid == token for easy multi-user testing.
    monkeypatch.setattr(
        "api.middleware.verify_access_token",
        lambda token: type("CloudBaseUserInfoStub", (), {"uid": token})(),
    )

    client = _authed_client(app)

    resp = client.post(
        f"/api/runtime/agents/{test_agent.id}/chat/runs",
        json={"thread_id": "t1", "message": "hello", "mode": "published"},
        headers={"Authorization": "Bearer u1"},
    )
    assert resp.status_code == 200
    run_id = resp.json()["run_id"]
    assert isinstance(run_id, int)

    run_repo = ChatRunRepository(db_session)
    run = run_repo.get(run_id)
    assert run is not None
    assert run.user_message == "hello"

    event_repo = ChatRunEventRepository(db_session)
    e1 = event_repo.append_event(run_id, {"id": 1, "text": "a"})
    e2 = event_repo.append_event(run_id, {"id": 2, "text": "b"})
    e3 = event_repo.append_event(run_id, {"done": True})

    with client.stream(
        "GET",
        f"/api/runtime/chat/runs/{run_id}/events?after_id=0&max_seconds=5",
        headers={"Authorization": "Bearer u1"},
    ) as r:
        assert r.status_code == 200
        body = "".join(list(r.iter_text()))

    assert f"id:{e1.id}" in body
    assert f"id:{e2.id}" in body
    assert f"id:{e3.id}" in body
    assert 'data: {"id": 1, "text": "a"}' in body
    assert 'data: {"id": 2, "text": "b"}' in body
    assert "data: " + json.dumps({"done": True}) in body

    # Different users should not be able to access this run.
    forbidden = client.get(
        f"/api/runtime/chat/runs/{run_id}/events?after_id=0&max_seconds=5",
        headers={"Authorization": "Bearer u2"},
    )
    assert forbidden.status_code == 404


def test_chat_run_stream_resume_after_id(app, db_session, monkeypatch):
    monkeypatch.setattr(
        "api.middleware.verify_access_token",
        lambda token: type("CloudBaseUserInfoStub", (), {"uid": token})(),
    )

    client = _authed_client(app)

    run_repo = ChatRunRepository(db_session)
    user = get_or_create_user_by_cloudbase(db_session, cloudbase_uid="u1")
    run = run_repo.create_run(agent_id=1, user_id=user.id, thread_id="t1", user_message="hi", mode="published")

    event_repo = ChatRunEventRepository(db_session)
    e1 = event_repo.append_event(run.id, {"id": 1, "text": "a"})
    e2 = event_repo.append_event(run.id, {"id": 2, "text": "b"})
    event_repo.append_event(run.id, {"done": True})

    with client.stream(
        "GET",
        f"/api/runtime/chat/runs/{run.id}/events?after_id={e1.id}&max_seconds=5",
        headers={"Authorization": "Bearer u1"},
    ) as r:
        assert r.status_code == 200
        body = "".join(list(r.iter_text()))

    assert f"id:{e1.id}" not in body
    assert f"id:{e2.id}" in body


def test_chat_run_stream_terminal_without_events_emits_done(app, db_session, monkeypatch):
    monkeypatch.setattr(
        "api.middleware.verify_access_token",
        lambda token: type("CloudBaseUserInfoStub", (), {"uid": token})(),
    )

    client = _authed_client(app)

    run_repo = ChatRunRepository(db_session)
    user = get_or_create_user_by_cloudbase(db_session, cloudbase_uid="u1")
    run = run_repo.create_run(agent_id=1, user_id=user.id, thread_id="t1", user_message="hi", mode="published")
    run_repo.mark_completed(run.id)

    with client.stream(
        "GET",
        f"/api/runtime/chat/runs/{run.id}/events?after_id=0&max_seconds=5",
        headers={"Authorization": "Bearer u1"},
    ) as r:
        assert r.status_code == 200
        body = "".join(list(r.iter_text()))

    assert '"done": true' in body
