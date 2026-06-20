"""API 路由定义"""

import json
import os
import time
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, UploadFile, File
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from src.api.engine_adapter import EngineAdapter
from src.api.models import SSEEvent
from src.config.loader import ConfigLoader
from src.context import SharedContext
from src.generator.llm import ChatMessage, LLMGenerator
from src.manifest import ManifestManager
from src.manager.store_manager import StoreManager
from src.pipeline.rag import RAGPipeline
from src.pipeline.react import ReActEngine
from src.tools.registry import ToolRegistry

router = APIRouter(prefix="/api")

# 允许的文件扩展名
ALLOWED_EXTENSIONS = {".docx", ".pdf", ".md", ".txt"}


# ============ 单例管理 ============

_engine_adapter: EngineAdapter | None = None
_store_manager: StoreManager | None = None
_manifest: ManifestManager | None = None


def _get_store_manager() -> StoreManager:
    """获取 StoreManager 单例"""
    global _store_manager
    if _store_manager is None:
        _store_manager = StoreManager()
    return _store_manager


def _get_manifest() -> ManifestManager:
    """获取 ManifestManager 单例"""
    global _manifest
    if _manifest is None:
        _manifest = ManifestManager()
    return _manifest


def _get_engine() -> EngineAdapter:
    """获取引擎适配器（单例）"""
    global _engine_adapter
    if _engine_adapter is not None:
        return _engine_adapter

    try:
        config_loader = ConfigLoader()
    except Exception as e:
        raise RuntimeError(f"配置加载失败，请检查 config/default.yaml: {e}")

    store_manager = _get_store_manager()
    llm_generator = LLMGenerator(config_loader.get_llm_config())

    pipeline = RAGPipeline(store_manager=store_manager, generator=llm_generator)

    tool_registry = ToolRegistry()
    shared_context = SharedContext()

    from src.tools.knowledge_query import KnowledgeQueryTool
    from src.tools.knowledge_save import KnowledgeSaveTool
    from src.tools.knowledge_ingest import KnowledgeIngestTool
    from src.tools.knowledge_delete import KnowledgeDeleteTool
    from src.tools.knowledge_list import KnowledgeListTool
    from src.tools.knowledge_stats import KnowledgeStatsTool
    from src.tools.system_info import SystemInfoTool
    from src.tools.web_search import WebSearchTool

    tool_registry.register(KnowledgeQueryTool(store_manager))
    tool_registry.register(KnowledgeSaveTool(store_manager, shared_context=shared_context))
    tool_registry.register(KnowledgeIngestTool(store_manager))
    tool_registry.register(KnowledgeDeleteTool(store_manager))
    tool_registry.register(KnowledgeListTool())
    tool_registry.register(KnowledgeStatsTool(store_manager))
    tool_registry.register(SystemInfoTool())
    tool_registry.register(WebSearchTool(config_loader))

    react_config = config_loader.get_react_config()
    engine = ReActEngine(
        pipeline=pipeline,
        tool_registry=tool_registry,
        max_tool_calls=react_config.max_tool_calls,
        fast_path_threshold=react_config.fast_path_threshold,
    )

    _engine_adapter = EngineAdapter(engine)
    return _engine_adapter


# ============ 请求/响应模型 ============


class ChatRequest(BaseModel):
    """Chat 请求"""
    question: str
    history: list[dict] | None = None


class IngestDirectoryRequest(BaseModel):
    """目录入库请求"""
    dirpath: str
    pattern: str = "*.docx|*.pdf"


class SaveQARequest(BaseModel):
    """保存问答请求"""
    question: str
    answer: str


class DeleteRequest(BaseModel):
    """删除文件请求"""
    filename: str


class IngestResponse(BaseModel):
    """入库响应"""
    filename: str
    chunks: int
    elapsed: float


class DeleteResponse(BaseModel):
    """删除响应"""
    deleted: int


# ============ Chat 端点 ============


@router.post("/chat")
async def chat(request: ChatRequest):
    """Chat 端点，SSE 流式响应"""
    adapter = _get_engine()

    # 转换历史消息格式
    history = None
    if request.history:
        history = [ChatMessage(role=msg["role"], content=msg["content"]) for msg in request.history]

    def event_generator():
        for event in adapter.run_stream(
            question=request.question,
            history=history,
        ):
            yield {"data": json.dumps(event.to_dict(), ensure_ascii=False)}

    return EventSourceResponse(event_generator())


# ============ 入库端点 ============


@router.post("/ingest")
async def ingest_file(file: UploadFile = File(...)):
    """文件入库端点，接收 multipart/form-data 文件上传"""
    # 校验文件类型
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return {"error": f"不支持的文件类型: {ext}，支持: {', '.join(ALLOWED_EXTENSIONS)}"}

    start_time = time.time()

    # 保存上传的文件到临时目录
    temp_dir = Path(".rag/uploads")
    temp_dir.mkdir(parents=True, exist_ok=True)
    temp_path = temp_dir / file.filename

    content = await file.read()
    with open(temp_path, "wb") as f:
        f.write(content)

    # 入库
    store_manager = _get_store_manager()
    manifest = _get_manifest()
    result = store_manager.ingest_if_changed(str(temp_path), manifest)

    elapsed = round(time.time() - start_time, 1)

    # 清理临时文件
    temp_path.unlink(missing_ok=True)

    return IngestResponse(
        filename=file.filename,
        chunks=result.get("chunks", 0),
        elapsed=elapsed,
    )


@router.post("/ingest-directory")
async def ingest_directory(request: IngestDirectoryRequest):
    """目录入库端点，返回 SSE 流式进度"""
    if not os.path.isdir(request.dirpath):

        async def error_gen():
            yield {"data": json.dumps(SSEEvent(type="error", content=f"目录不存在: {request.dirpath}").to_dict(), ensure_ascii=False)}
            yield {"data": json.dumps(SSEEvent(type="done").to_dict())}

        return EventSourceResponse(error_gen())

    def event_generator():
        store_manager = _get_store_manager()
        manifest = _get_manifest()

        try:
            yield {"data": json.dumps(SSEEvent(type="parsing", content=f"开始解析目录: {request.dirpath}").to_dict(), ensure_ascii=False)}

            # 获取目录中的文件
            extensions = request.pattern.split("|")
            extensions = [ext.strip().replace("*", "") for ext in extensions]

            files = [f for f in os.listdir(request.dirpath) if any(f.endswith(ext) for ext in extensions)]

            if not files:
                yield {"data": json.dumps(SSEEvent(type="error", content="目录中没有匹配的文件").to_dict(), ensure_ascii=False)}
                yield {"data": json.dumps(SSEEvent(type="done").to_dict())}
                return

            yield {"data": json.dumps(SSEEvent(type="parsing", content=f"找到 {len(files)} 个文件").to_dict(), ensure_ascii=False)}
            yield {"data": json.dumps(SSEEvent(type="chunking", content="开始分块和向量化...").to_dict(), ensure_ascii=False)}

            start_time = time.time()
            result = store_manager.ingest_directory(request.dirpath, request.pattern, manifest)
            elapsed = round(time.time() - start_time, 1)

            yield {"data": json.dumps(SSEEvent(type="progress", content=f"成功: {result['success']}, 失败: {result['failed']}, 跳过: {result['skipped']}").to_dict(), ensure_ascii=False)}
            yield {"data": json.dumps(SSEEvent(type="progress", content=f"总块数: {result['total_chunks']}, 耗时: {elapsed}s").to_dict(), ensure_ascii=False)}
            yield {"data": json.dumps(SSEEvent(type="done", content=f"入库完成").to_dict(), ensure_ascii=False)}

        except Exception as e:
            yield {"data": json.dumps(SSEEvent(type="error", content=str(e)).to_dict(), ensure_ascii=False)}

    return EventSourceResponse(event_generator())


# ============ 保存问答端点 ============


@router.post("/save")
async def save_qa(request: SaveQARequest):
    """保存问答端点"""
    start_time = time.time()

    # 生成 Markdown 内容
    content = f"# {request.question}\n\n{request.answer}"

    # 确定保存目录
    save_dir = Path("saved_qa")
    save_dir.mkdir(exist_ok=True)

    # 生成文件名
    filename = f"qa_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    filepath = save_dir / filename

    # 写入文件
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)

    # 入库
    store_manager = _get_store_manager()
    manifest = _get_manifest()
    result = store_manager.ingest_if_changed(str(filepath), manifest)

    elapsed = round(time.time() - start_time, 1)

    return IngestResponse(
        filename=filename,
        chunks=result.get("chunks", 0),
        elapsed=elapsed,
    )


# ============ 删除文件端点 ============


@router.post("/delete")
async def delete_file(request: DeleteRequest):
    """删除文件端点"""
    store_manager = _get_store_manager()
    manifest = _get_manifest()

    # 尝试匹配文件路径
    files = store_manager.list_files()
    matched_file = None
    for f in files:
        if f == request.filename or os.path.basename(f) == request.filename:
            matched_file = f
            break

    if not matched_file:
        return {"error": f"未找到文件: {request.filename}"}

    # 删除向量数据
    deleted = store_manager.delete_file(matched_file)

    # 统一用 basename 匹配删除 manifest 条目
    target_name = os.path.basename(matched_file)
    for key in list(manifest.list_all().keys()):
        if os.path.basename(key) == target_name:
            manifest.remove(key)

    return DeleteResponse(deleted=deleted)


# ============ 清空历史端点 ============


@router.post("/clear")
async def clear_history():
    """清空对话历史（由前端管理，后端返回成功确认）"""
    return {"status": "ok", "message": "对话历史已清空"}


# ============ 引用来源端点 ============


@router.get("/refs")
async def get_refs():
    """获取上一次查询的引用来源"""
    adapter = _get_engine()
    contexts = adapter.engine.last_contexts

    if not contexts:
        return {"refs": []}

    refs = []
    seen = set()
    for ctx in contexts:
        key = f"{ctx.metadata.filename}:{ctx.chunk_index}"
        if key not in seen:
            seen.add(key)
            refs.append({
                "filename": ctx.metadata.filename,
                "chunk_index": ctx.chunk_index,
                "score": round(ctx.score, 4),
                "content_preview": ctx.content[:100],
            })

    return {"refs": refs}


# ============ 指令列表接口 ============


@router.get("/commands")
async def get_commands():
    """获取 REPL 命令列表"""
    return [
        {"name": "/clear", "description": "清空对话历史"},
        {"name": "/sources", "description": "列出已入库文件"},
        {"name": "/refs", "description": "显示上一次回答的引用来源"},
        {"name": "/stats", "description": "查看统计信息"},
        {"name": "/save", "description": "保存上一轮问答到知识库"},
        {"name": "/help", "description": "显示帮助"},
        {"name": "/quit", "description": "退出"},
    ]


# ============ 快捷键配置接口 ============


@router.get("/shortcuts")
async def get_shortcuts():
    """获取快捷键配置"""
    return [
        {"key": "ctrl+enter", "action": "send", "description": "发送消息"},
        {"key": "ctrl+l", "action": "clear", "description": "清空对话历史"},
        {"key": "ctrl+s", "action": "save", "description": "保存问答到知识库"},
        {"key": "ctrl+r", "action": "refs", "description": "显示引用来源"},
        {"key": "ctrl+i", "action": "files", "description": "列出已入库文件"},
        {"key": "ctrl+/", "action": "help", "description": "显示帮助"},
    ]


# ============ 动作列表接口 ============


@router.get("/actions")
async def get_actions():
    """获取可用动作列表"""
    return [
        {"id": "save", "label": "保存问答", "icon": "💾", "endpoint": "/api/save"},
        {"id": "clear", "label": "清空历史", "icon": "🗑️", "endpoint": "/api/clear"},
        {"id": "refs", "label": "查看引用", "icon": "📖", "endpoint": "/api/refs"},
        {"id": "files", "label": "文件列表", "icon": "📁", "endpoint": "/api/files"},
        {"id": "stats", "label": "统计信息", "icon": "📊", "endpoint": "/api/stats"},
    ]


# ============ 状态查询端点 ============


@router.get("/stats")
async def get_stats():
    """获取统计信息"""
    store_manager = _get_store_manager()
    stats = store_manager.stats()

    return {
        "total_chunks": stats["total_chunks"],
        "total_files": stats["total_files"],
        "embedding_provider": stats["embedding_provider"],
        "embedding_dimension": stats["embedding_dimension"],
    }


# ============ 已入库文件列表 ============


@router.get("/files")
async def get_files():
    """获取已入库文件列表"""
    store_manager = _get_store_manager()
    files = store_manager.list_files()

    return {"files": files}
