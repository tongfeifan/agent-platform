# Packages

这个目录用于存放共享的代码包。

## 未来扩展

当项目需要拆分为多个微服务时，可以将共享代码提取到这里：

- `common/` - 共享的数据库配置、模型、工具函数等
- `shared-types/` - TypeScript/Python 类型定义（前后端共享）
- `sdk/` - 服务间调用的 SDK

## 当前状态

目前项目只有一个后端服务，所有代码都在 `apps/backend/` 中。

当需要拆分服务时：
1. 将共享代码提取到 `packages/common/`
2. 在 `apps/services/` 中创建新的微服务
3. 各服务通过 `packages/common/` 共享代码

