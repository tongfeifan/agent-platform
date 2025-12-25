# Agent 版本管理系统实现总结

## 概述

实现了真正的发布和版本管理功能，确保发布后的配置被冻结，配置态的修改不会影响已发布的版本。

## 核心特性

### 1. 配置快照机制
- 发布时创建 `AgentVersion` 记录，保存配置快照
- 已发布的配置被冻结，不可修改
- 编辑态配置（`Agent.config`）可随时修改，不影响已发布版本

### 2. 单一发布版本策略
- 每个 Agent 只保留一个发布版本
- 发布新版本时，自动取消旧版本发布
- 历史版本记录保留在 `agent_versions` 表中用于审计

### 3. 运行模式隔离
- **Published 模式**: 使用已发布版本的冻结配置
- **Debug 模式**: 使用当前编辑态配置（允许调试未发布的 Agent）

## 数据模型变更

### AgentVersion 模型（新增）
```python
- id: 主键
- agent_id: 关联 Agent
- version: 版本号（如 "1.0.0"）
- config: 冻结的完整配置快照
- published_at: 发布时间
- created_at, updated_at: 时间戳
```

### Agent 模型（修改）
```python
- published_version_id: 指向当前发布版本（可为 None）
- config: 编辑态配置（可随时修改）
- status: DRAFT/PUBLISHED/ARCHIVED
- version: 当前发布版本号（冗余字段）
- published_at: 当前发布时间（冗余字段）
```

## API 变更

### Management Service

#### 发布接口（修改）
```
POST /api/management/agents/{agent_id}/publish
{
  "version": "1.0.0"
}
```
**行为变更**:
- 创建 `AgentVersion` 快照
- 如果已有发布版本，自动取消旧版本
- 更新 `Agent.published_version_id` 指向新版本

#### 取消发布接口（修改）
```
POST /api/management/agents/{agent_id}/unpublish
```
**行为变更**:
- 清除 `Agent.published_version_id`
- 保留 `AgentVersion` 历史记录

#### 配置修改接口（行为不变）
```
PUT /api/management/agents/{agent_id}/config
```
- 只修改 `Agent.config`（编辑态）
- **不影响**已发布版本的配置

### Runtime Service

#### 聊天接口（新增 mode 参数）
```
POST /api/runtime/agents/{agent_id}/chat
{
  "message": "Hello",
  "thread_id": "xxx",
  "mode": "published"  // 新增：可选值 "published" | "debug"
}
```

**mode 参数说明**:
- `"published"` (默认): 使用已发布版本的配置
  - Agent 必须是 PUBLISHED 状态
  - 从 `AgentVersion` 读取冻结的配置
- `"debug"`: 使用当前编辑态配置
  - 允许调试未发布的 Agent
  - 从 `Agent.config` 读取配置

## 缓存机制升级

### 缓存 Key 结构
从 `agent_id` 升级为 `(agent_id, version, mode)` 元组

### 缓存失效策略
```python
# 失效特定版本和模式
invalidate_agent_cache(agent_id, version="1.0.0", mode="debug")

# 失效该 agent 的所有缓存
invalidate_agent_cache(agent_id)
```

## 数据流程

```mermaid
graph TD
    A[Agent 编辑态] -->|修改配置| B[Agent.config]
    A -->|发布 v1.0.0| C[创建 AgentVersion 快照]
    C --> D[Agent.published_version_id = v1]
    B -.不影响.-> C
    
    E[Runtime mode=published] --> F{读取配置}
    F -->|published| G[从 AgentVersion 读取]
    F -->|debug| H[从 Agent.config 读取]
    
    I[发布 v2.0.0] --> J[取消 v1.0.0 发布]
    I --> K[创建新 AgentVersion 快照]
    K --> L[Agent.published_version_id = v2]
    J -.保留历史.-> C
```

## 数据库迁移

运行迁移脚本：
```bash
python scripts/migrate_add_agent_version.py
```

迁移内容：
1. 创建 `agent_versions` 表
2. 为现有已发布 Agent 创建版本记录
3. 添加 `Agent.published_version_id` 字段

## 测试覆盖

### Management Service 测试
- ✅ 发布时创建版本快照
- ✅ 新版本发布取消旧版本
- ✅ 配置修改不影响已发布版本（配置隔离）
- ✅ 取消发布清除版本关联但保留历史

### Runtime Service 测试
- ✅ Debug 模式读取编辑态配置
- ✅ Published 模式读取已发布配置
- ✅ Published 模式要求 Agent 必须已发布
- ✅ 缓存支持版本和模式维度

## 使用示例

### 场景 1: 开发和发布流程
```python
# 1. 创建 Agent（DRAFT 状态）
agent = create_agent({"name": "My Agent", ...})

# 2. 配置 Agent
update_agent_config(agent.id, config)

# 3. 使用 debug 模式测试
chat(agent.id, message="test", mode="debug")

# 4. 满意后发布
publish_agent(agent.id, version="1.0.0")

# 5. 用户使用已发布版本
chat(agent.id, message="hello", mode="published")

# 6. 继续开发新功能（修改配置）
update_agent_config(agent.id, new_config)

# 7. 用户仍然使用 v1.0.0（不受影响）
chat(agent.id, message="hello", mode="published")  # 使用旧配置

# 8. 测试新配置
chat(agent.id, message="test new features", mode="debug")  # 使用新配置

# 9. 发布 v2.0.0
publish_agent(agent.id, version="2.0.0")  # 自动取消 v1.0.0
```

### 场景 2: 配置隔离验证
```python
# 发布 Agent
publish_agent(agent.id, version="1.0.0")
# AgentVersion 记录保存了当前配置快照

# 修改 Agent 配置
update_agent_config(agent.id, modified_config)
# Agent.config 已更新

# 使用 published 模式（读取快照）
chat(agent.id, mode="published")  # 使用原始配置

# 使用 debug 模式（读取编辑态）
chat(agent.id, mode="debug")  # 使用修改后的配置
```

## 向后兼容性

- ✅ 默认 `mode="published"` 保持向后兼容
- ✅ 现有 API 调用无需修改
- ✅ 数据库迁移自动处理现有数据

## 文件清单

### 新增文件
- `packages/common/models/agent_version.py`
- `packages/common/repositories/agent_version_repository.py`
- `scripts/migrate_add_agent_version.py`

### 修改文件
- `packages/common/models/agent.py`
- `packages/common/models/__init__.py`
- `packages/common/repositories/agent_repository.py`
- `packages/common/repositories/__init__.py`
- `apps/services/management-service/services/agent_service.py`
- `apps/services/runtime-service/services/agent_runtime_service.py`
- `apps/services/runtime-service/services/agent_instance_cache.py`
- `apps/services/runtime-service/schemas/runtime.py`
- `apps/services/runtime-service/api/routers/agents.py`
- `apps/services/management-service/tests/test_agent_service.py`
- `apps/services/runtime-service/tests/test_agent_runtime_service.py`

## 注意事项

1. **缓存失效**: 发布新版本后，建议调用 `invalidate_agent_cache(agent_id)` 清除旧缓存
2. **版本号管理**: 建议使用语义化版本号（如 1.0.0, 1.1.0, 2.0.0）
3. **历史保留**: AgentVersion 记录不会被删除，用于审计和回滚
4. **模式选择**: 生产环境使用 `mode="published"`，开发调试使用 `mode="debug"`

