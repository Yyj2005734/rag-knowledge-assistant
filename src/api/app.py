"""FastAPI 应用入口"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.config.loader import ConfigLoader

logger = logging.getLogger(__name__)

# 创建 FastAPI 应用
app = FastAPI(
    title="Knowledge-RAG API",
    description="RAG 知识库问答系统后端 API",
    version="1.0.0",
)

# 配置 CORS
config_loader = ConfigLoader()
api_config = config_loader.get_api_config()

# 处理通配符
origins = []
for origin in api_config.cors_origins:
    if "*" in origin:
        origins = ["*"]
        break
    origins.append(origin)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
from src.api.routes import router

app.include_router(router)


@app.get("/", include_in_schema=False)
async def root():
    """根路径 - API 信息"""
    return {
        "name": "Knowledge-RAG API",
        "version": "1.0.0",
        "docs": "/docs",
        "message": "请访问 /docs 查看 API 文档",
    }


@app.get("/health")
async def health():
    """健康检查"""
    return {"status": "ok"}
