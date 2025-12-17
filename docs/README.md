# API 文档

本目录包含自动生成的API文档。

## 生成文档

使用以下命令生成文档：

```bash
# 生成所有服务的文档
make docs

# 或生成特定服务的文档
make docs-management  # 管理服务文档
make docs-runtime     # 运行时服务文档
```

## 查看文档

生成文档后，可以通过以下方式查看：

1. **静态HTML文档**（推荐）：
   - 管理服务：打开 `docs/management-service/index.html`
   - 运行时服务：打开 `docs/runtime-service/index.html`

2. **Swagger UI**（开发时）：
   - 管理服务：http://localhost:8000/docs
   - 运行时服务：http://localhost:8001/docs

3. **ReDoc**（开发时）：
   - 管理服务：http://localhost:8000/redoc
   - 运行时服务：http://localhost:8001/redoc

4. **OpenAPI JSON规范**：
   - 管理服务：`docs/management-service/openapi.json`
   - 运行时服务：`docs/runtime-service/openapi.json`
   - 或直接访问：http://localhost:8000/openapi.json

## 文档工具说明

- **redoc-cli**: 用于生成静态HTML文档（需要Node.js）
- 如果没有安装Node.js，可以访问运行中的服务的 `/docs` 端点查看Swagger UI文档

