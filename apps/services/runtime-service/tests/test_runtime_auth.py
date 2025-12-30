from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.dependencies import get_db
from api.middleware import AuthMiddleware
from api.routers.agents import router as agents_router


def test_runtime_chat_requires_auth(db_session, monkeypatch):
    app = FastAPI()
    app.add_middleware(AuthMiddleware)
    app.include_router(agents_router, prefix="/api/runtime")

    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db

    client = TestClient(app)

    response = client.post("/api/runtime/agents/1/chat", json={"thread_id": "t1", "message": "hi"})
    assert response.status_code == 401

    monkeypatch.setattr(
        "api.middleware.verify_access_token",
        lambda _: type("CloudBaseUserInfoStub", (), {"uid": "u1"})(),
    )

    response = client.post(
        "/api/runtime/agents/1/chat",
        json={},
        headers={"Authorization": "Bearer test-token"},
    )
    assert response.status_code == 422


def test_runtime_published_agents_is_public(db_session, published_agent):
    app = FastAPI()
    app.add_middleware(AuthMiddleware)
    app.include_router(agents_router, prefix="/api/runtime")

    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db

    client = TestClient(app)

    response = client.get("/api/runtime/agents/published")
    assert response.status_code == 200
    assert any(item["id"] == published_agent.id for item in response.json())
