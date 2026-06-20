"""API 单元测试 - 根据 rag_backend_api_v2.md 更新"""

import sys
import os
import tempfile
from pathlib import Path

import pytest

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestAPIConfig:
    """测试 API 配置"""

    def test_get_api_config(self):
        """测试获取 API 配置"""
        from src.config.loader import ConfigLoader, APIConfig

        config_loader = ConfigLoader()
        api_config = config_loader.get_api_config()

        assert isinstance(api_config, APIConfig)
        assert api_config.host == "0.0.0.0"
        assert api_config.port == 8000
        assert isinstance(api_config.cors_origins, list)


class TestSSEEvent:
    """测试 SSEEvent 模型"""

    def test_sse_event_answer(self):
        """测试 answer 事件"""
        from src.api.models import SSEEvent

        event = SSEEvent(type="answer", content="测试内容")
        dict_result = event.to_dict()
        assert dict_result["type"] == "answer"
        assert dict_result["content"] == "测试内容"

    def test_sse_event_done(self):
        """测试 done 事件只有 type 字段"""
        from src.api.models import SSEEvent

        event = SSEEvent(type="done")
        dict_result = event.to_dict()
        assert dict_result == {"type": "done"}

    def test_sse_event_tool_call(self):
        """测试 tool_call 事件"""
        from src.api.models import SSEEvent

        event = SSEEvent(
            type="tool_call",
            content="调用工具",
            tool_name="web_search",
            params={"query": "test"},
        )
        dict_result = event.to_dict()
        assert dict_result["type"] == "tool_call"
        assert dict_result["tool_name"] == "web_search"
        assert dict_result["params"] == {"query": "test"}

    def test_sse_event_tool_result_success(self):
        """测试 tool_result 成功事件"""
        from src.api.models import SSEEvent

        event = SSEEvent(
            type="tool_result",
            content="✓ web_search  1.5s",
            tool_name="web_search",
            success=True,
            elapsed=1.5,
        )
        dict_result = event.to_dict()
        assert dict_result["success"] is True
        assert dict_result["elapsed"] == 1.5

    def test_sse_event_tool_result_error(self):
        """测试 tool_result 失败事件"""
        from src.api.models import SSEEvent

        event = SSEEvent(
            type="tool_result",
            content="✗ web_search  0.5s  API 错误",
            tool_name="web_search",
            success=False,
            elapsed=0.5,
            error="API 错误",
        )
        dict_result = event.to_dict()
        assert dict_result["success"] is False
        assert dict_result["error"] == "API 错误"

    def test_sse_event_error(self):
        """测试 error 事件"""
        from src.api.models import SSEEvent

        event = SSEEvent(type="error", content="LLM 调用失败")
        dict_result = event.to_dict()
        assert dict_result["type"] == "error"
        assert dict_result["content"] == "LLM 调用失败"

    def test_sse_event_thought(self):
        """测试 thought 事件"""
        from src.api.models import SSEEvent

        event = SSEEvent(type="thought", content="让我分析一下这个问题")
        dict_result = event.to_dict()
        assert dict_result["type"] == "thought"
        assert dict_result["content"] == "让我分析一下这个问题"


class TestReActEvent:
    """测试 ReActEvent 模型"""

    def test_react_event_thought(self):
        """测试 thought 事件"""
        from src.pipeline.react import ReActEvent, ReActEventType

        event = ReActEvent(type=ReActEventType.THOUGHT, content="思考内容")
        assert event.type == ReActEventType.THOUGHT
        assert event.content == "思考内容"

    def test_react_event_tool_call(self):
        """测试 tool_call 事件"""
        from src.pipeline.react import ReActEvent, ReActEventType

        event = ReActEvent(
            type=ReActEventType.TOOL_CALL,
            tool_name="web_search",
            tool_params={"query": "测试"},
        )
        assert event.type == ReActEventType.TOOL_CALL
        assert event.tool_name == "web_search"
        assert event.tool_params == {"query": "测试"}

    def test_react_event_tool_result_success(self):
        """测试 tool_result 成功事件"""
        from src.pipeline.react import ReActEvent, ReActEventType

        event = ReActEvent(
            type=ReActEventType.TOOL_RESULT,
            tool_name="web_search",
            tool_success=True,
            tool_elapsed=1.5,
            content="搜索结果",
        )
        assert event.type == ReActEventType.TOOL_RESULT
        assert event.tool_success is True
        assert event.tool_elapsed == 1.5

    def test_react_event_tool_result_error(self):
        """测试 tool_result 失败事件"""
        from src.pipeline.react import ReActEvent, ReActEventType

        event = ReActEvent(
            type=ReActEventType.TOOL_RESULT,
            tool_name="web_search",
            tool_success=False,
            tool_elapsed=0.5,
            content="API 错误",
        )
        assert event.type == ReActEventType.TOOL_RESULT
        assert event.tool_success is False
        assert event.content == "API 错误"

    def test_react_event_answer(self):
        """测试 answer 事件"""
        from src.pipeline.react import ReActEvent, ReActEventType

        event = ReActEvent(type=ReActEventType.ANSWER, content="最终答案")
        assert event.type == ReActEventType.ANSWER
        assert event.content == "最终答案"

    def test_react_event_error(self):
        """测试 error 事件"""
        from src.pipeline.react import ReActEvent, ReActEventType

        event = ReActEvent(type=ReActEventType.ERROR, content="执行错误")
        assert event.type == ReActEventType.ERROR
        assert event.content == "执行错误"

    def test_react_event_done(self):
        """测试 done 事件"""
        from src.pipeline.react import ReActEvent, ReActEventType

        event = ReActEvent(type=ReActEventType.DONE)
        assert event.type == ReActEventType.DONE


class TestEngineAdapter:
    """测试 EngineAdapter"""

    def test_adapter_init(self):
        """测试适配器初始化"""
        from src.api.engine_adapter import EngineAdapter

        # 创建一个模拟的 ReActEngine
        class MockEngine:
            pass

        adapter = EngineAdapter(MockEngine())
        assert adapter.engine is not None


class TestApp:
    """测试 FastAPI 应用"""

    def test_app_creation(self):
        """测试应用创建"""
        from src.api.app import app

        assert app is not None
        assert app.title == "Knowledge-RAG API"
        assert app.version == "1.0.0"

    def test_routes_count(self):
        """测试路由数量"""
        from src.api.app import app

        # root, health + chat + ingest + ingest-directory + save + delete + commands + shortcuts + actions + stats + files
        assert len(app.routes) >= 10

    def test_root_endpoint(self):
        """测试根路径"""
        from src.api.app import app

        routes = [r.path for r in app.routes]
        assert "/" in routes

    def test_health_endpoint(self):
        """测试健康检查路径"""
        from src.api.app import app

        routes = [r.path for r in app.routes]
        assert "/health" in routes


class TestRoutesChat:
    """测试 Chat 路由"""

    def test_chat_route_exists(self):
        """测试 chat 端点存在"""
        from src.api.app import app

        routes = [r.path for r in app.routes]
        assert "/api/chat" in routes


class TestRoutesIngest:
    """测试入库路由"""

    def test_ingest_route_exists(self):
        """测试 ingest 端点存在"""
        from src.api.app import app

        routes = [r.path for r in app.routes]
        assert "/api/ingest" in routes

    def test_ingest_directory_route_exists(self):
        """测试 ingest-directory 端点存在"""
        from src.api.app import app

        routes = [r.path for r in app.routes]
        assert "/api/ingest-directory" in routes


class TestRoutesSave:
    """测试保存问答路由"""

    def test_save_route_exists(self):
        """测试 save 端点存在"""
        from src.api.app import app

        routes = [r.path for r in app.routes]
        assert "/api/save" in routes


class TestRoutesDelete:
    """测试删除路由"""

    def test_delete_route_exists(self):
        """测试 delete 端点存在"""
        from src.api.app import app

        routes = [r.path for r in app.routes]
        assert "/api/delete" in routes


class TestRoutesMetadata:
    """测试元数据路由"""

    def test_commands_route_exists(self):
        """测试 commands 端点存在"""
        from src.api.app import app

        routes = [r.path for r in app.routes]
        assert "/api/commands" in routes

    def test_shortcuts_route_exists(self):
        """测试 shortcuts 端点存在"""
        from src.api.app import app

        routes = [r.path for r in app.routes]
        assert "/api/shortcuts" in routes

    def test_actions_route_exists(self):
        """测试 actions 端点存在"""
        from src.api.app import app

        routes = [r.path for r in app.routes]
        assert "/api/actions" in routes

    def test_clear_route_exists(self):
        """测试 clear 端点存在"""
        from src.api.app import app

        routes = [r.path for r in app.routes]
        assert "/api/clear" in routes

    def test_refs_route_exists(self):
        """测试 refs 端点存在"""
        from src.api.app import app

        routes = [r.path for r in app.routes]
        assert "/api/refs" in routes

    @pytest.mark.asyncio
    async def test_clear_endpoint(self):
        """测试 clear 端点"""
        from src.api.routes import clear_history

        result = await clear_history()
        assert result["status"] == "ok"
        assert "清空" in result["message"]

    @pytest.mark.asyncio
    async def test_refs_endpoint(self):
        """测试 refs 端点"""
        from src.api.routes import get_refs

        result = await get_refs()
        assert "refs" in result
        assert isinstance(result["refs"], list)

    @pytest.mark.asyncio
    async def test_commands_response_format(self):
        """测试 commands 响应格式"""
        from src.api.routes import get_commands

        commands = await get_commands()
        assert isinstance(commands, list)
        assert len(commands) >= 5

        # 验证每个命令的格式
        for cmd in commands:
            assert "name" in cmd
            assert "description" in cmd
            assert cmd["name"].startswith("/")

    @pytest.mark.asyncio
    async def test_shortcuts_response_format(self):
        """测试 shortcuts 响应格式"""
        from src.api.routes import get_shortcuts

        shortcuts = await get_shortcuts()
        assert isinstance(shortcuts, list)
        assert len(shortcuts) >= 3

        # 验证每个快捷键的格式
        for s in shortcuts:
            assert "key" in s
            assert "action" in s
            assert "description" in s

    @pytest.mark.asyncio
    async def test_actions_response_format(self):
        """测试 actions 响应格式"""
        from src.api.routes import get_actions

        actions = await get_actions()
        assert isinstance(actions, list)
        assert len(actions) >= 3

        # 验证每个动作的格式
        for a in actions:
            assert "id" in a
            assert "label" in a
            assert "icon" in a
            assert "endpoint" in a


class TestRoutesStatus:
    """测试状态路由"""

    def test_stats_route_exists(self):
        """测试 stats 端点存在"""
        from src.api.app import app

        routes = [r.path for r in app.routes]
        assert "/api/stats" in routes

    def test_files_route_exists(self):
        """测试 files 端点存在"""
        from src.api.app import app

        routes = [r.path for r in app.routes]
        assert "/api/files" in routes

    @pytest.mark.asyncio
    async def test_stats_response_format(self):
        """测试 stats 响应格式"""
        from src.api.routes import get_stats

        stats = await get_stats()
        assert "total_files" in stats
        assert "total_chunks" in stats
        assert "embedding_provider" in stats
        assert "embedding_dimension" in stats
        assert isinstance(stats["total_files"], int)
        assert isinstance(stats["total_chunks"], int)

    @pytest.mark.asyncio
    async def test_files_response_format(self):
        """测试 files 响应格式"""
        from src.api.routes import get_files

        result = await get_files()
        assert "files" in result
        assert isinstance(result["files"], list)


class TestRequestModels:
    """测试请求模型"""

    def test_chat_request(self):
        """测试 ChatRequest 模型"""
        from src.api.routes import ChatRequest

        request = ChatRequest(question="你好")
        assert request.question == "你好"
        assert request.history is None

    def test_chat_request_with_history(self):
        """测试 ChatRequest 带历史"""
        from src.api.routes import ChatRequest

        history = [
            {"role": "user", "content": "之前的问题"},
            {"role": "assistant", "content": "之前的回答"},
        ]
        request = ChatRequest(question="你好", history=history)
        assert len(request.history) == 2

    def test_ingest_directory_request(self):
        """测试 IngestDirectoryRequest 模型"""
        from src.api.routes import IngestDirectoryRequest

        request = IngestDirectoryRequest(dirpath="/path/to/dir")
        assert request.dirpath == "/path/to/dir"
        assert request.pattern == "*.docx|*.pdf"

    def test_save_qa_request(self):
        """测试 SaveQARequest 模型"""
        from src.api.routes import SaveQARequest

        request = SaveQARequest(question="问题", answer="回答")
        assert request.question == "问题"
        assert request.answer == "回答"

    def test_delete_request(self):
        """测试 DeleteRequest 模型"""
        from src.api.routes import DeleteRequest

        request = DeleteRequest(filename="test.docx")
        assert request.filename == "test.docx"


class TestResponseModels:
    """测试响应模型"""

    def test_ingest_response(self):
        """测试 IngestResponse 模型"""
        from src.api.routes import IngestResponse

        response = IngestResponse(filename="test.docx", chunks=10, elapsed=1.5)
        assert response.filename == "test.docx"
        assert response.chunks == 10
        assert response.elapsed == 1.5

    def test_delete_response(self):
        """测试 DeleteResponse 模型"""
        from src.api.routes import DeleteResponse

        response = DeleteResponse(deleted=5)
        assert response.deleted == 5


class TestFileValidation:
    """测试文件类型校验"""

    def test_allowed_extensions(self):
        """测试允许的文件扩展名"""
        from src.api.routes import ALLOWED_EXTENSIONS

        assert ".docx" in ALLOWED_EXTENSIONS
        assert ".pdf" in ALLOWED_EXTENSIONS
        assert ".md" in ALLOWED_EXTENSIONS
        assert ".txt" in ALLOWED_EXTENSIONS
        assert ".exe" not in ALLOWED_EXTENSIONS


class TestSingletonManagement:
    """测试单例管理"""

    def test_get_store_manager_singleton(self):
        """测试 StoreManager 单例"""
        from src.api.routes import _get_store_manager

        manager1 = _get_store_manager()
        manager2 = _get_store_manager()
        assert manager1 is manager2

    def test_get_manifest_singleton(self):
        """测试 ManifestManager 单例"""
        from src.api.routes import _get_manifest

        manifest1 = _get_manifest()
        manifest2 = _get_manifest()
        assert manifest1 is manifest2


def test_all_imports():
    """测试所有 API 模块可导入"""
    from src.api import app
    from src.api.app import app as fastapi_app
    from src.api.models import SSEEvent
    from src.api.engine_adapter import EngineAdapter
    from src.pipeline.react import ReActEvent, ReActEventType
    from src.api.routes import (
        router,
        ChatRequest,
        IngestDirectoryRequest,
        SaveQARequest,
        DeleteRequest,
        IngestResponse,
        DeleteResponse,
        ALLOWED_EXTENSIONS,
    )

    print("[PASS] test_all_imports")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
