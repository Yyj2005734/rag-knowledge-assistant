"""启动入口：python -m src.api"""

import uvicorn

from src.config.loader import ConfigLoader


def main():
    """启动 API 服务"""
    config_loader = ConfigLoader()
    api_config = config_loader.get_api_config()

    display_host = "localhost" if api_config.host == "0.0.0.0" else api_config.host
    print(f"启动 Knowledge-RAG API 服务...")
    print(f"  地址: http://{display_host}:{api_config.port}")
    print(f"  文档: http://{display_host}:{api_config.port}/docs")

    uvicorn.run(
        "src.api.app:app",
        host=api_config.host,
        port=api_config.port,
        reload=True,
    )


if __name__ == "__main__":
    main()
