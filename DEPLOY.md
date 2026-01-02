# CloudBase 部署说明

由于 CloudBase Framework 的插件加载机制存在问题，建议使用以下方式部署：

## 方式一：CloudBase 控制台手动部署（推荐）

### 1. 部署 Management Service

1. 登录 [CloudBase 控制台](https://console.cloud.tencent.com/tcb)
2. 进入环境 `cloud1-7g8clj4m983cac84`
3. 进入"云托管" -> "服务管理"
4. 点击"新建服务"
5. 配置信息：
   - 服务名称：`management-service`
   - 服务路径：`/api/management`
   - 部署方式：选择"代码包上传"或"镜像部署"
   - 如果选择代码包：
     - 构建方式：Dockerfile
     - Dockerfile 路径：`apps/services/management-service/Dockerfile`
     - 构建上下文：项目根目录（`.`）
   - 容器端口：`8000`
6. 配置环境变量：
   - `DATABASE_URL`: MySQL 连接字符串
   - `JWT_SECRET_KEY`: JWT 密钥
   - `JWT_ALGORITHM`: HS256
   - （可选）Sentry：`SENTRY_DSN_MANAGEMENT`（或统一用 `SENTRY_DSN`）+ `SENTRY_ENABLE_LOGS=true`
7. 点击"创建并部署"

### 2. 部署 Runtime Service

重复上述步骤，配置：
- 服务名称：`runtime-service`
- 服务路径：`/api/runtime`
- Dockerfile 路径：`apps/services/runtime-service/Dockerfile`
- 容器端口：`8001`
- 环境变量：`DATABASE_URL` 等（可选 Sentry：`SENTRY_DSN_RUNTIME`/`SENTRY_DSN` + `SENTRY_ENABLE_LOGS=true`）

### 3. 部署前端

1. 在控制台进入"静态网站托管"
2. 点击"上传文件"
3. 先构建前端：
   ```bash
   cd apps/frontend
   # 可选：在构建时注入 Sentry（示例见 apps/frontend/.env.example）
   # VITE_SENTRY_DSN=... VITE_SENTRY_ENABLE_LOGS=true npm run build
   npm install
   npm run build
   ```
4. 上传 `apps/frontend/dist` 目录下的所有文件

## 方式二：使用 CLI 直接部署（如果支持）

如果 CloudBase CLI 支持直接部署 Docker 服务，可以使用：

```bash
# 部署 Management Service
cloudbase run deploy \
  -e cloud1-7g8clj4m983cac84 \
  -s management-service \
  --path . \
  --dockerfile apps/services/management-service/Dockerfile \
  --containerPort 8000

# 部署 Runtime Service
cloudbase run deploy \
  -e cloud1-7g8clj4m983cac84 \
  -s runtime-service \
  --path . \
  --dockerfile apps/services/runtime-service/Dockerfile \
  --containerPort 8001

# 部署前端
cd apps/frontend
npm run build
cloudbase hosting deploy dist -e cloud1-7g8clj4m983cac84
```

## 注意事项

1. **数据库配置**：确保在 CloudBase 控制台已创建 MySQL 数据库，并配置好连接信息
2. **环境变量**：两个服务必须使用相同的 `DATABASE_URL`
3. **CORS 配置**：Runtime Service 的 CORS 需要配置为生产域名
4. **服务路径**：确保服务路径配置正确（`/api/management` 和 `/api/runtime`）
