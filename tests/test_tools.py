"""工具模块测试"""

import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 检查是否有 sentence_transformers
try:
    import sentence_transformers
    HAS_SENTENCE_TRANSFORMERS = True
except ImportError:
    HAS_SENTENCE_TRANSFORMERS = False


def test_tool_result():
    """测试 ToolResult 数据结构"""
    from src.tools.base import ToolResult

    # 成功结果
    result = ToolResult(
        success=True,
        output="测试输出",
        metadata={"key": "value"}
    )
    assert result.success is True
    assert result.output == "测试输出"
    assert result.error is None
    assert result.metadata == {"key": "value"}
    assert result.elapsed == 0.0

    # 失败结果
    error_result = ToolResult(
        success=False,
        output="",
        error="连接超时"
    )
    assert error_result.success is False
    assert error_result.error == "连接超时"

    print("[PASS] test_tool_result")


def test_tool_registry():
    """测试 ToolRegistry 注册中心"""
    from src.tools.registry import ToolRegistry
    from src.tools.base import BaseTool, ToolResult

    # 创建测试工具
    class MockTool(BaseTool):
        @property
        def name(self) -> str:
            return "mock_tool"

        @property
        def description(self) -> str:
            return "测试工具"

        @property
        def parameters(self) -> dict:
            return {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "查询"}
                },
                "required": ["query"]
            }

        def execute(self, **kwargs) -> ToolResult:
            return ToolResult(success=True, output="mock result")

    registry = ToolRegistry()
    tool = MockTool()

    # 注册工具
    registry.register(tool)
    assert len(registry.list_tools()) == 1

    # 按名获取
    retrieved = registry.get("mock_tool")
    assert retrieved is not None
    assert retrieved.name == "mock_tool"

    # 获取不存在的工具
    assert registry.get("nonexistent") is None

    # 导出 schema
    schema = registry.to_function_schema()
    assert len(schema) == 1
    assert schema[0]["type"] == "function"
    assert schema[0]["function"]["name"] == "mock_tool"
    assert schema[0]["function"]["description"] == "测试工具"
    assert "properties" in schema[0]["function"]["parameters"]

    print("[PASS] test_tool_registry")


def test_config_loader():
    """测试配置加载"""
    from src.config.loader import ConfigLoader

    config_loader = ConfigLoader()

    # TavilyConfig
    tavily_config = config_loader.get_tavily_config()
    assert hasattr(tavily_config, "api_key")
    assert hasattr(tavily_config, "max_results")
    assert hasattr(tavily_config, "search_depth")
    assert tavily_config.max_results == 10
    assert tavily_config.search_depth == "basic"

    # ToolsConfig
    tools_config = config_loader.get_tools_config()
    assert hasattr(tools_config, "rerank_threshold")
    assert hasattr(tools_config, "enable_web_search")
    assert tools_config.rerank_threshold == 0.3
    assert tools_config.enable_web_search is True

    print("[PASS] test_config_loader")


def test_knowledge_query_tool():
    """测试 KnowledgeQueryTool"""
    if not HAS_SENTENCE_TRANSFORMERS:
        print("[SKIP] test_knowledge_query_tool (缺少 sentence_transformers)")
        return

    from src.tools.knowledge_query import KnowledgeQueryTool

    # 检查属性
    tool = KnowledgeQueryTool.__new__(KnowledgeQueryTool)
    assert tool.name == "knowledge_query"
    assert "question" in tool.parameters["properties"]
    assert "question" in tool.parameters["required"]

    print("[PASS] test_knowledge_query_tool")


def test_knowledge_save_tool():
    """测试 KnowledgeSaveTool"""
    if not HAS_SENTENCE_TRANSFORMERS:
        print("[SKIP] test_knowledge_save_tool (缺少 sentence_transformers)")
        return

    from src.tools.knowledge_save import KnowledgeSaveTool

    # 检查属性
    tool = KnowledgeSaveTool.__new__(KnowledgeSaveTool)
    assert tool.name == "knowledge_save"
    assert "content" in tool.parameters["properties"]
    assert "filename" in tool.parameters["properties"]
    assert "content" in tool.parameters["required"]
    assert "filename" in tool.parameters["required"]

    print("[PASS] test_knowledge_save_tool")


def test_web_search_tool():
    """测试 WebSearchTool"""
    from src.tools.web_search import WebSearchTool
    from src.config.loader import ConfigLoader

    # 检查属性
    config_loader = ConfigLoader()
    tool = WebSearchTool(config_loader)
    assert tool.name == "web_search"
    assert "query" in tool.parameters["properties"]
    assert "query" in tool.parameters["required"]

    # 测试 execute 方法（可能成功或失败，取决于 API key 配置）
    result = tool.execute(query="test")
    # 如果 API key 未配置，应该返回错误
    # 如果 API key 已配置，可能返回搜索结果或网络错误
    # 这里只验证不抛异常
    assert hasattr(result, "success")

    print("[PASS] test_web_search_tool")


def test_all_base_import():
    """测试基础模块可导入"""
    from src.tools.base import BaseTool, ToolResult
    from src.tools.registry import ToolRegistry

    print("[PASS] test_all_base_import")


if __name__ == "__main__":
    test_tool_result()
    test_tool_registry()
    test_config_loader()
    test_knowledge_query_tool()
    test_knowledge_save_tool()
    test_web_search_tool()
    test_all_base_import()
    print("\n[PASS] All tests passed!")
