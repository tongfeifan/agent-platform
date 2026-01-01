# 服务端代码评估报告

更新时间：2026-01-01  
范围：`apps/services/management-service/`、`apps/services/runtime-service/`、`packages/common/`

## 结论（是否值得改）

- 架构拆分（管理面/运行面 + `packages/common` 共享）总体合理，且有一定测试覆盖；不建议“大重构/重写”。
- 但存在若干高风险/高收益点（安全与隐私、可观测性配置、性能阻塞、事务一致性）：值得做一轮“有边界的整改”（以 P0/P1 为主），可显著降低线上风险与维护成本。

## 现状亮点（合理性/简洁性/复用性）

- **分层清晰**：router/service/repository/schema 基本成型（如 `apps/services/management-service/api/routers/`、`apps/services/runtime-service/services/`、`packages/common/repositories/`）。
- **发布/版本快照机制思路正确**：发布态与编辑态隔离、`published/debug` 两种运行模式和缓存维度清晰（`apps/services/runtime-service/services/agent_executor.py:65`，`VERSION_MANAGEMENT_IMPLEMENTATION.md:1`）。
- **流式与断线续传可用性强**：SSE + `run_id` 续传机制落地且有单测（`apps/services/runtime-service/api/routers/agents.py:88`，`apps/services/runtime-service/tests/test_chat_runs_api.py:1`）。
- **部分工程细节有“踩坑后修复”的痕迹**：如 sqlite 迁移锁、代理环境变量清理、langgraph/aiosqlite 兼容（`packages/common/database/migration.py:1`，`apps/services/runtime-service/services/proxy_utils.py:1`，`apps/services/runtime-service/services/llm_adapter.py:180`）。

## 主要问题与改动收益（按优先级）

### P0（强烈建议：安全/隐私与稳定性）

1) **敏感信息/隐私风险**
- Sentry DSN 硬编码在代码中：`apps/services/management-service/main.py:29`、`apps/services/runtime-service/main.py:23`。
- Sentry 开启 `send_default_pii=True`：同上。风险是把用户标识/请求信息带出系统（默认不建议）。
- 全局异常处理把 `str(exc)` 回给客户端：`apps/services/management-service/main.py:81`、`apps/services/runtime-service/main.py:122`。线上等同“信息泄露接口”，也不利于稳定的错误契约。
- HTTP 出站日志默认记录 headers+body：`packages/common/utils/http_logging.py:40`。即使 header 有简单脱敏，body 仍可能包含 token、prompt、用户输入等敏感数据。

收益：降低泄露与合规风险；减少“线上报错把内部细节暴露给用户”的不可控面；降低日志成本与噪音。

2) **鉴权链路可能阻塞事件循环**
- CloudBase token 验证使用同步 `httpx.Client`：`packages/common/auth/cloudbase_auth.py:42`。
- 该调用发生在 async middleware/请求链路中：`apps/services/runtime-service/api/middleware.py:38`、`apps/services/management-service/api/middleware.py:72`。

收益：改善并发/尾延迟，对外部鉴权接口抖动更鲁棒；减少“单点外部依赖拖垮服务”的概率。

### P1（建议：一致性/可维护性/可扩展）

1) **身份语义不一致（同名不同义）**
- management：`request.state.user_id` 是内部 `users.id`（int）：`apps/services/management-service/api/middleware.py:144`。
- runtime：`request.state.user_id` 是 CloudBase uid（str）：`apps/services/runtime-service/api/middleware.py:68`。

风险：跨服务埋点/审计/权限复用时非常容易误用；新同事阅读成本高。

2) **事务边界与一致性较弱**
- `BaseRepository` 在 `create/update/delete` 内部直接 `commit()`：`packages/common/repositories/base.py:25`。

风险：service 层很难保证“一个业务操作=一个事务”；多表写入/幂等/重试会越来越别扭；发布流程等涉及多步写入时存在中间状态提前落库的问题。

3) **配置兼容性缺口**
- `deserialize_full_config()` 遇到旧格式直接 `None`：`packages/common/config/config_manager.py:31`，运行态会直接报 “Invalid agent config”。

风险：历史数据/迁移不完整会把运行态打死；也增加了灰度/回滚成本。

### P2（可选：删繁就简或补齐落地）

1) **疑似无效参数/过度设计**
- `RuntimeConfig.get_runtime_config()` 产出的 `runtime_config` 当前看没有被真正用于 deepagents/langgraph 构建（`apps/services/runtime-service/services/agent_executor.py:128` -> `apps/services/runtime-service/services/llm_adapter.py:400`）。

建议：要么删掉减少噪音，要么真正把它接入 agent 构建参数，避免“看起来可配、实际上没生效”的错觉。

2) **两服务初始化逻辑重复**
- lifespan/migration/openapi/security/exception handler 在两服务高度相似（`apps/services/management-service/main.py:56`，`apps/services/runtime-service/main.py:64`）。

建议：可做“轻量抽取”（app factory/小工具函数）但避免引入复杂框架与过度抽象。

## TODO List（建议分批交付）

### P0（1–2 天）

- [x] Sentry DSN 改为环境变量注入；默认 DSN 为空则不启用（`apps/services/management-service/main.py:29`，`apps/services/runtime-service/main.py:23`）。
- [x] 默认关闭 `send_default_pii`，按需白名单/配置启用（同上）。
- [x] 全局异常响应不回传 `str(exc)`；仅返回通用错误码/trace_id，把细节留在日志/Sentry（`apps/services/management-service/main.py:81`，`apps/services/runtime-service/main.py:122`）。
- [x] 出站 HTTP 日志默认不打 body/headers（或仅 dev 打开）；补充敏感字段脱敏策略（`packages/common/utils/http_logging.py:40`）。
- [x] 鉴权调用改为 async（`httpx.AsyncClient`）或 `to_thread` 包装同步调用，并加短 TTL 缓存（token->uid），减少外部依赖抖动影响（`packages/common/auth/cloudbase_auth.py:29`）。

### P1（2–5 天）

- [x] 统一 runtime 与 management 的“用户标识语义”：runtime 至少另存 `cloudbase_uid`，避免误用 `user_id`（`apps/services/runtime-service/api/middleware.py:68`）。
- [x] 把事务提交从 repository 下沉挪到 service（先从 publish/多表写入路径开始）；引入 `Session.begin()` 或显式事务边界（`packages/common/repositories/base.py:25`，`apps/services/management-service/services/publish_service.py:1`）。
- [x] `deserialize_full_config` 增加旧配置迁移/兜底策略，避免历史数据导致运行失败（`packages/common/config/config_manager.py:31`）。

### P2（按需求）

- [x] 要么删除 `RuntimeConfig` 与 `runtime_config` 传参，要么把它真正接入 deepagents/langgraph 的可配置项（`packages/common/config/runtime_config.py:6`，`apps/services/runtime-service/services/llm_adapter.py:400`）。
- [x] 抽取两服务重复的 FastAPI 初始化逻辑为“轻量 app factory”（避免为了复用而复用）。
