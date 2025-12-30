# Runtime Service Tests

## LLM 集成测试（默认跳过）

`tests/test_agent_runtime_service.py` 里包含需要真实调用 LLM 的用例，默认会跳过以避免在本地/CI 因网络或密钥配置导致卡住。

- 运行方式：`RUN_LLM_TESTS=1 uv run pytest -q`
- 需要：配置真实的 `OPENAI_API_KEY` / `ANTHROPIC_API_KEY`（或对应 `*_AUTH_TOKEN` / `DEFAULT_LLM_API_KEY`）

## 为什么有时会“跑完了但进程不退出”

运行时服务在异步模式下会使用 SQLite 的异步 checkpointer（`aiosqlite`），它会创建后台线程/连接。
在 pytest 中我们会自动切换为 `MemorySaver`（见 `services/llm_adapter.py`），避免测试结束时残留后台资源导致进程退出卡住。

