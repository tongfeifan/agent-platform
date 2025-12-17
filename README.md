# Agent Platform

Agent Platform 是一个 monorepo 项目，包含两个微服务（管理服务和运行服务）以及前端应用。

## 项目结构

```
agent-platform/
├── apps/
│   ├── services/
│   │   ├── management-service/    # 管理服务（智能体管理、创建、配置、开发、发布）
│   │   └── runtime-service/       # 运行服务（运行已发布的智能体）
│   └── frontend/                   # 前端应用（待创建）
├── packages/
│   └── common/                     # 公共数据库包（共享模型、Repository等）
└── Makefile                        # 统一构建命令
```

## 快速开始

### 安装依赖

```bash
make install
```

### 启动开发服务器

```bash
# 同时启动管理服务和运行服务
make dev

# 或分别启动
make management  # 管理服务（端口 8000）
make runtime     # 运行服务（端口 8001）
```

### 其他命令

```bash
make help        # 查看所有可用命令
make test        # 运行测试
```

## 服务说明

### 管理服务 (Management Service)

管理服务位于 `apps/services/management-service/`，负责：

- 用户管理（CRUD）
- 工作空间管理（CRUD）
- 智能体管理：创建、配置、开发、发布等

**端口**: 8000

**主要 API**:
- `/api/users` - 用户管理
- `/api/workspaces` - 工作空间管理
- `/api/agents` - 智能体管理
- `/api/agents/{id}/publish` - 发布智能体
- `/api/agents/{id}/unpublish` - 取消发布智能体

### 运行服务 (Runtime Service)

运行服务位于 `apps/services/runtime-service/`，负责：

- 运行已发布的智能体
- 处理用户请求
- 执行智能体逻辑

**端口**: 8001

**主要 API**:
- `/api/agents/published` - 获取已发布的智能体列表
- `/api/agents/{id}` - 获取已发布的智能体详情
- `/api/agents/{id}/run` - 运行智能体

### 公共数据库包 (Common Package)

公共数据库包位于 `packages/common/`，包含：

- 数据库连接和会话管理
- 数据模型（User, Workspace, Agent）
- Repository 层
- 基础 Schema

两个服务通过共享数据库进行通信。

## 技术栈

- FastAPI - Web 框架
- SQLAlchemy - ORM
- SQLite (开发) / PostgreSQL (生产)
- uv - Python 包管理

## 环境变量

- `DATABASE_URL` - 数据库连接字符串（默认使用 SQLite）

## 前端应用

前端应用位于 `apps/frontend/`，目前尚未创建。

