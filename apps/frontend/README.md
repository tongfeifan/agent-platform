# Frontend

Agent Platform 前端应用。

## 技术栈

- **Vite** - 构建工具
- **React 19** - UI 框架
- **TypeScript** - 类型系统
- **Ant Design** - UI 组件库

## 开发

```bash
# 安装依赖
npm install

# 启动开发服务器（端口 3000）
npm run dev

# 或使用 Makefile
make frontend
```

## 构建

```bash
npm run build
```

## 配置

- 开发服务器端口：3000
- API 代理：`/api` 请求会代理到 `http://localhost:8000`
- 配置文件：`vite.config.ts`
- 环境变量：`apps/frontend/.env`（示例见 `apps/frontend/.env.example`）
  - Sentry（可选）：`VITE_SENTRY_DSN` / `VITE_SENTRY_ENABLE_LOGS`

## 项目结构

```
frontend/
├── src/
│   ├── App.tsx          # 主应用组件
│   ├── main.tsx         # 入口文件
│   └── assets/          # 静态资源
├── public/              # 公共文件
├── vite.config.ts       # Vite 配置
└── package.json         # 依赖配置
