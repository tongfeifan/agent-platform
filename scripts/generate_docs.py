#!/usr/bin/env python3
"""
生成API文档的工具脚本

用法:
    python scripts/generate_docs.py management  # 生成管理服务文档
    python scripts/generate_docs.py runtime     # 生成运行时服务文档
    python scripts/generate_docs.py all         # 生成所有服务文档
"""
import json
import sys
import importlib.util
from pathlib import Path
from typing import Any

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


def export_openapi_json(service_name: str) -> dict[str, Any]:
    """导出指定服务的OpenAPI JSON规范"""
    # 设置环境变量避免数据库初始化
    import os
    os.environ["DOCS_GENERATION"] = "true"

    if service_name == "management":
        service_dir = project_root / "apps" / "services" / "management-service"
        output_dir = project_root / "docs" / "management-service"
    elif service_name == "runtime":
        service_dir = project_root / "apps" / "services" / "runtime-service"
        output_dir = project_root / "docs" / "runtime-service"
    else:
        raise ValueError(f"未知的服务名称: {service_name}")

    # The two services share top-level module names (main/api/schemas/services). Importing both in the
    # same Python process will cause module cache collisions (e.g. `import main` returning the first
    # service's module). To avoid this, we (1) load `main.py` by file path under a unique module name
    # and (2) cleanup any modules loaded from the service directory after exporting OpenAPI.
    original_sys_path = list(sys.path)
    original_cwd = os.getcwd()
    modules_before = set(sys.modules.keys())
    sys.path.insert(0, str(service_dir))
    os.chdir(service_dir)
    try:
        main_path = service_dir / "main.py"
        module_name = f"openapi_export_{service_name}_main"
        spec = importlib.util.spec_from_file_location(module_name, main_path)
        if spec is None or spec.loader is None:
            raise RuntimeError(f"无法加载模块: {main_path}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
        app = getattr(module, "app")
    finally:
        os.chdir(original_cwd)
        sys.path[:] = original_sys_path

        # Remove modules that were imported from this service directory to prevent collisions when
        # exporting the other service in the same process.
        for name in set(sys.modules.keys()) - modules_before:
            mod = sys.modules.get(name)
            mod_file = getattr(mod, "__file__", None)
            if not mod_file:
                continue
            try:
                if Path(mod_file).resolve().is_relative_to(service_dir.resolve()):
                    del sys.modules[name]
            except Exception:
                continue

    # 创建输出目录
    output_dir.mkdir(parents=True, exist_ok=True)

    # 获取OpenAPI规范（不会触发lifespan）
    openapi_schema = app.openapi()

    # 保存JSON文件
    json_path = output_dir / "openapi.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(openapi_schema, f, indent=2, ensure_ascii=False)

    print(f"✓ 已导出 {service_name} 服务的OpenAPI规范到: {json_path}")
    return openapi_schema


def generate_html_docs(service_name: str) -> None:
    """生成HTML文档（使用redoc-cli）"""
    import subprocess

    output_dir = project_root / "docs" / f"{service_name}-service"
    json_path = output_dir / "openapi.json"
    html_path = output_dir / "index.html"

    if not json_path.exists():
        print(f"错误: 找不到OpenAPI JSON文件: {json_path}")
        print("请先运行导出命令生成JSON文件")
        return

    # 检查是否安装了redoc-cli
    try:
        result = subprocess.run(
            ["npx", "--yes", "redoc-cli", "bundle", str(json_path), "-o", str(html_path)],
            capture_output=True,
            text=True,
            check=True,
        )
        print(f"✓ 已生成HTML文档: {html_path}")
        print(f"  在浏览器中打开: file://{html_path.absolute()}")
    except subprocess.CalledProcessError as e:
        print(f"错误: 生成HTML文档失败")
        print(f"输出: {e.stdout}")
        print(f"错误: {e.stderr}")
        print("\n提示: 需要安装Node.js和npm才能使用redoc-cli")
        print("或者访问 http://localhost:8000/docs 查看Swagger UI文档")
    except FileNotFoundError:
        print("错误: 未找到npx命令")
        print("请安装Node.js: https://nodejs.org/")
        print("或者访问 http://localhost:8000/docs 查看Swagger UI文档")


def main() -> None:
    """主函数"""
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    service_arg = sys.argv[1].lower()

    if service_arg == "all":
        services = ["management", "runtime"]
    elif service_arg in ["management", "runtime"]:
        services = [service_arg]
    else:
        print(f"错误: 未知的服务名称: {service_arg}")
        print(__doc__)
        sys.exit(1)

    for service in services:
        print(f"\n正在处理 {service} 服务...")
        try:
            export_openapi_json(service)
            generate_html_docs(service)
        except Exception as e:
            print(f"错误: 处理 {service} 服务时出错: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    main()
