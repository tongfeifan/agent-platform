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
        # 修改sys.path以正确导入
        service_dir = project_root / "apps" / "services" / "management-service"
        sys.path.insert(0, str(service_dir))
        # 临时修改工作目录
        original_cwd = os.getcwd()
        os.chdir(service_dir)
        try:
            from main import app
        finally:
            os.chdir(original_cwd)
        output_dir = project_root / "docs" / "management-service"
    elif service_name == "runtime":
        service_dir = project_root / "apps" / "services" / "runtime-service"
        sys.path.insert(0, str(service_dir))
        original_cwd = os.getcwd()
        os.chdir(service_dir)
        try:
            from main import app
        finally:
            os.chdir(original_cwd)
        output_dir = project_root / "docs" / "runtime-service"
    else:
        raise ValueError(f"未知的服务名称: {service_name}")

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

