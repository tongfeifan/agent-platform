import pytest
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from packages.common.repositories.chat_thread_repository import ChatThreadRepository
from schemas.agent import AgentCreate
from schemas.user import UserRegister
from schemas.workspace import WorkspaceCreate
from services.agent_service import AgentService
from services.user_service import UserService
from services.workspace_service import WorkspaceService


def _create_user_and_workspace(db_session: Session) -> tuple[int, int]:
    user_service = UserService(db_session)
    user = user_service.register_user(
        UserRegister(
            username="thread_test_user",
            email="thread_test_user@example.com",
            nick_name="Thread Test User",
            password="password123",
        )
    )

    workspace_service = WorkspaceService(db_session)
    workspace = workspace_service.create_workspace(
        WorkspaceCreate(name="Thread Test Workspace", description="test"), user.id
    )
    return user.id, workspace.id


def test_chat_threads_thread_id_unique_per_agent_mode(db_session: Session) -> None:
    """
    thread_id should NOT be globally unique.
    It should be unique only within (agent_id, thread_id, mode).
    """
    _, workspace_id = _create_user_and_workspace(db_session)

    agent_service = AgentService(db_session)
    agent_1 = agent_service.create_agent(
        AgentCreate(name="Agent 1", description="a1", workspace_id=workspace_id)
    )
    agent_2 = agent_service.create_agent(
        AgentCreate(name="Agent 2", description="a2", workspace_id=workspace_id)
    )

    repo = ChatThreadRepository(db_session)
    user_a = "u-a"
    user_b = "u-b"

    # Same thread_id across different agents should be allowed.
    repo.create_or_update(agent_id=agent_1.id, user_id=user_a, thread_id="shared-thread", mode="published")
    repo.create_or_update(agent_id=agent_2.id, user_id=user_a, thread_id="shared-thread", mode="published")

    # Same thread_id within the same agent but different mode should be allowed.
    repo.create_or_update(agent_id=agent_1.id, user_id=user_a, thread_id="shared-by-mode", mode="published")
    repo.create_or_update(agent_id=agent_1.id, user_id=user_a, thread_id="shared-by-mode", mode="debug")

    # Same thread_id within the same agent/mode but different users should be allowed.
    repo.create_or_update(agent_id=agent_1.id, user_id=user_a, thread_id="shared-by-user", mode="published")
    repo.create_or_update(agent_id=agent_1.id, user_id=user_b, thread_id="shared-by-user", mode="published")

    # But within the same (agent_id, thread_id, mode) it should remain unique.
    with pytest.raises(IntegrityError):
        repo.create(
            agent_id=agent_1.id,
            user_id=user_a,
            thread_id="shared-thread",
            mode="published",
            title="dup",
        )
    db_session.rollback()
