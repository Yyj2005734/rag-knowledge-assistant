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


class TestEngineAdapter:
    """测试 EngineAdapter"""

    def test_parse_params_empty(self):
        """测试空参数解析"""
        from src.api.engine_adapter import EngineAdapter

        adapter = EngineAdapter.__new__(EngineAdapter)
        assert adapter._parse_params("") == {}

    def test_parse_params_simple(self):
        """测试简单参数解析"""
        from src.api.engine_adapter import EngineAdapter

        adapter = EngineAdapter.__new__(EngineAdapter)
        params = adapter._parse_params("query='问题', top_k=5")
        assert params["query"] == "问题"
        assert params["top_k"] == 5

    def test_parse_params_double_quotes(self):
        """测试双引号参数解析"""
        from src.api.engine_adapter import EngineAdapter

        adapter = EngineAdapter.__new__(EngineAdapter)
        params = adapter._parse_params('query="测试问题"')
        assert params["query"] == "测试问题"

    def test_parse_params_float(self):
        """测试浮点数参数解析"""
        from src.api.engine_adapter import EngineAdapter

        adapter = EngineAdapter.__new__(EngineAdapter)
        params = adapter._parse_params("threshold=0.7")
        assert params["threshold"] == 0.7

    def test_parse_params_bool(self):
        """测试布尔值参数解析"""
        from src.api.engine_adapter import EngineAdapter

        adapter = EngineAdapter.__new__(EngineAdapter)
        params = adapter._parse_params("enabled=true")
        assert params["enabled"] is True

    def test_pattern_tool_call(self):
        """测试工具调用模式匹配"""
        from src.api.engine_adapter import TOOL_CALL_PATTERN

        # 标准格式
        match = TOOL_CALL_PATTERN.match("⚙ web_search(query='问题')")
        assert match is not None
        assert match.group(1) == "web_search"
        assert match.group(2) == "query='问题'"

        # 多参数
        match = TOOL_CALL_PATTERN.match("⚙ knowledge_query(question='问题', top_k=5)")
        assert match is not None
        assert match.group(1) == "knowledge_query"

    def test_pattern_tool_result_success(self):
        """测试工具成功结果模式匹配"""
        from src.api.engine_adapter import TOOL_RESULT_SUCCESS_PATTERN

        match = TOOL_RESULT_SUCCESS_PATTERN.match("✓ web_search  1.5s")
        assert match is not None
        assert match.group(1) == "web_search"
        assert match.group(2) == "1.5"

        # 不带小数
        match = TOOL_RESULT_SUCCESS_PATTERN.match("✓ knowledge_query  2s")
        assert match is not None
        assert match.group(2) == "2"

    def test_pattern_tool_result_error(self):
        """测试工具失败结果模式匹配"""
        from src.api.engine_adapter import TOOL_RESULT_ERROR_PATTERN

        match = TOOL_RESULT_ERROR_PATTERN.match("✗ web_search  0.5s  API 错误")
        assert match is not None
        assert match.group(1) == "web_search"
        assert match.group(2) == "0.5"
        assert match.group(3) == "API 错误"

        # 错误信息包含空格
        match = TOOL_RESULT_ERROR_PATTERN.match("✗ knowledge_query  1.2s  Connection timeout")
        assert match is not None
        assert match.group(3) == "Connection timeout"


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


def test_all_imports():
    """测试所有 API 模块可导入"""
    from src.api import app
    from src.api.app import app as fastapi_app
    from src.api.models import SSEEvent
    from src.api.engine_adapter import EngineAdapter
    from src.api.routes import (
        router,
        ChatRequest,
        IngestDirectoryRequest,
        SaveQARequest,
        DeleteRequest,
        IngestResponse,
        DeleteResponse,
    )

    print("[PASS] test_all_imports")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
