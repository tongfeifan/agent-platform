import pytest


def test_sqlite_db_path_from_url_parsing():
    from services.llm_adapter import _sqlite_db_path_from_url

    assert _sqlite_db_path_from_url(None) == "./agent_platform.db"
    assert _sqlite_db_path_from_url("sqlite:///./test.db") == "./test.db"
    assert _sqlite_db_path_from_url("sqlite:///:memory:") == ":memory:"
    assert _sqlite_db_path_from_url("sqlite:////tmp/test.db") == "/tmp/test.db"


@pytest.mark.asyncio
async def test_patch_aiosqlite_connection_makes_async_sqlite_saver_setup_work():
    import aiosqlite
    from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

    from services.llm_adapter import _patch_aiosqlite_connection_for_langgraph

    conn = await aiosqlite.connect(":memory:")
    try:
        assert not hasattr(conn, "is_alive")

        _patch_aiosqlite_connection_for_langgraph(conn)
        assert hasattr(conn, "is_alive")
        assert conn.is_alive() is True

        saver = AsyncSqliteSaver(conn)
        await saver.setup()
    finally:
        await conn.close()

