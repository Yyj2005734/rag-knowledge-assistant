"""ReAct 引擎测试"""

import sys
import os

import pytest

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config.loader import ConfigLoader, ReactConfig
from src.generator.llm import ChatMessage, LLMGenerator
from src.manager.store_manager import StoreManager
from src.pipeline.rag import RAGPipeline
from src.pipeline.react import ReActEngine
from src.prompt.builder import PromptBuilder, REACT_SYSTEM_PROMPT
from src.tools.base import BaseTool, ToolResult
from src.tools.registry import ToolRegistry


class MockTool(BaseTool):
    """模拟工具，用于测试"""

    def __init__(self, name: str = "mock_tool", output: str = "mock result"):
        self._name = name
        self._output = output

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str:
        return f"模拟工具: {self._name}"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "查询参数"}
            },
            "required": ["query"]
        }

    def execute(self, **kwargs) -> ToolResult:
        return ToolResult(success=True, output=self._output)


class TestReactConfig:
    """测试 ReactConfig 配置"""

    def test_react_config_defaults(self):
        """测试 ReactConfig 默认值"""
        config = ReactConfig()
        assert config.enabled is True
        assert config.max_tool_calls == 3
        assert config.fast_path_threshold == 0.7

    def test_react_config_custom(self):
        """测试 ReactConfig 自定义值"""
        config = ReactConfig(
            enabled=False,
            max_tool_calls=5,
            fast_path_threshold=0.8
        )
        assert config.enabled is False
        assert config.max_tool_calls == 5
        assert config.fast_path_threshold == 0.8


class TestConfigLoaderReact:
    """测试配置加载器的 React 配置"""

    def test_get_react_config(self):
        """测试 get_react_config 方法"""
        config_loader = ConfigLoader()
        react_config = config_loader.get_react_config()

        assert isinstance(react_config, ReactConfig)
        assert hasattr(react_config, "enabled")
        assert hasattr(react_config, "max_tool_calls")
        assert hasattr(react_config, "fast_path_threshold")


class TestPromptBuilderReact:
    """测试 PromptBuilder 的 ReAct 相关方法"""

    def test_react_system_prompt_exists(self):
        """测试 REACT_SYSTEM_PROMPT 存在"""
        assert REACT_SYSTEM_PROMPT is not None
        assert len(REACT_SYSTEM_PROMPT) > 0

    def test_react_system_prompt_contains_key_elements(self):
        """测试 REACT_SYSTEM_PROMPT 包含关键元素"""
        assert "{current_date}" in REACT_SYSTEM_PROMPT
        assert "Thought" in REACT_SYSTEM_PROMPT or "思考" in REACT_SYSTEM_PROMPT
        assert "工具" in REACT_SYSTEM_PROMPT

    def test_build_react_system_without_contexts(self):
        """测试 build_react_system 无检索结果"""
        messages = PromptBuilder.build_react_system()

        assert len(messages) == 1
        assert messages[0].role == "system"
        assert "2026年" in messages[0].content  # 当前年份

    def test_build_react_system_with_contexts(self):
        """测试 build_react_system 有检索结果"""
        from src.vectorstore.base import SearchResult
        from src.metadata.extractor import DocumentMeta

        # 创建模拟检索结果
        mock_metadata = DocumentMeta(
            filename="test.txt",
            filepath="/test.txt",
            suffix=".txt"
        )
        contexts = [
            SearchResult(
                content="测试内容1",
                score=0.9,
                chunk_index=0,
                metadata=mock_metadata
            ),
            SearchResult(
                content="测试内容2",
                score=0.8,
                chunk_index=1,
                metadata=mock_metadata
            )
        ]

        messages = PromptBuilder.build_react_system(contexts=contexts)

        # 应该有 system + user + assistant 三条消息
        assert len(messages) == 3
        assert messages[0].role == "system"
        assert messages[1].role == "user"
        assert messages[2].role == "assistant"
        assert "测试内容1" in messages[1].content
        assert "测试内容2" in messages[1].content

    def test_build_react_system_with_tool_registry(self):
        """测试 build_react_system 带工具注册中心"""
        registry = ToolRegistry()
        registry.register(MockTool("test_tool", "测试输出"))

        messages = PromptBuilder.build_react_system(tool_registry=registry)

        assert len(messages) == 1
        assert messages[0].role == "system"


class TestToolRegistry:
    """测试工具注册中心"""

    def test_register_and_get(self):
        """测试注册和获取工具"""
        registry = ToolRegistry()
        tool = MockTool("test_tool")
        registry.register(tool)

        retrieved = registry.get("test_tool")
        assert retrieved is not None
        assert retrieved.name == "test_tool"

    def test_list_tools(self):
        """测试列出工具"""
        registry = ToolRegistry()
        registry.register(MockTool("tool1"))
        registry.register(MockTool("tool2"))

        tools = registry.list_tools()
        assert len(tools) == 2
        tool_names = [t.name for t in tools]
        assert "tool1" in tool_names
        assert "tool2" in tool_names

    def test_to_function_schema(self):
        """测试导出为 OpenAI function calling 格式"""
        registry = ToolRegistry()
        registry.register(MockTool("test_tool"))

        schema = registry.to_function_schema()
        assert len(schema) == 1
        assert schema[0]["type"] == "function"
        assert schema[0]["function"]["name"] == "test_tool"
        assert "parameters" in schema[0]["function"]

    def test_get_nonexistent_tool(self):
        """测试获取不存在的工具"""
        registry = ToolRegistry()
        assert registry.get("nonexistent") is None


class TestReActEngine:
    """测试 ReAct 引擎"""

    def test_react_engine_init(self):
        """测试 ReAct 引擎初始化"""
        config_loader = ConfigLoader()
        store_manager = StoreManager()
        llm_generator = LLMGenerator(config_loader.get_llm_config())

        pipeline = RAGPipeline(
            store_manager=store_manager,
            generator=llm_generator,
        )
        tool_registry = ToolRegistry()

        engine = ReActEngine(
            pipeline=pipeline,
            tool_registry=tool_registry,
            max_tool_calls=5,
            fast_path_threshold=0.8,
        )

        assert engine.pipeline is pipeline
        assert engine.tool_registry is tool_registry
        assert engine.max_tool_calls == 5
        assert engine.fast_path_threshold == 0.8
        assert engine.last_contexts == []

    def test_react_engine_default_params(self):
        """测试 ReAct 引擎默认参数"""
        config_loader = ConfigLoader()
        store_manager = StoreManager()
        llm_generator = LLMGenerator(config_loader.get_llm_config())

        pipeline = RAGPipeline(
            store_manager=store_manager,
            generator=llm_generator,
        )
        tool_registry = ToolRegistry()

        engine = ReActEngine(
            pipeline=pipeline,
            tool_registry=tool_registry,
        )

        assert engine.max_tool_calls == 3
        assert engine.fast_path_threshold == 0.7

    def test_react_engine_generator_property(self):
        """测试 ReAct 引擎的 generator 属性"""
        config_loader = ConfigLoader()
        store_manager = StoreManager()
        llm_generator = LLMGenerator(config_loader.get_llm_config())

        pipeline = RAGPipeline(
            store_manager=store_manager,
            generator=llm_generator,
        )
        tool_registry = ToolRegistry()

        engine = ReActEngine(
            pipeline=pipeline,
            tool_registry=tool_registry,
        )

        assert engine.generator is llm_generator


class TestRAGPipeline:
    """测试 RAG Pipeline（精简后）"""

    def test_rag_pipeline_init(self):
        """测试 RAG Pipeline 初始化"""
        config_loader = ConfigLoader()
        store_manager = StoreManager()
        llm_generator = LLMGenerator(config_loader.get_llm_config())

        pipeline = RAGPipeline(
            store_manager=store_manager,
            generator=llm_generator,
        )

        assert pipeline.store_manager is store_manager
        assert pipeline.generator is llm_generator
        assert pipeline.last_contexts == []

    def test_rag_pipeline_run_exists(self):
        """测试 RAG Pipeline 的 run 方法存在"""
        config_loader = ConfigLoader()
        store_manager = StoreManager()
        llm_generator = LLMGenerator(config_loader.get_llm_config())

        pipeline = RAGPipeline(
            store_manager=store_manager,
            generator=llm_generator,
        )

        assert hasattr(pipeline, "run")
        assert callable(pipeline.run)

    def test_rag_pipeline_run_structured_exists(self):
        """测试 RAG Pipeline 的 run_structured 方法存在"""
        config_loader = ConfigLoader()
        store_manager = StoreManager()
        llm_generator = LLMGenerator(config_loader.get_llm_config())

        pipeline = RAGPipeline(
            store_manager=store_manager,
            generator=llm_generator,
        )

        assert hasattr(pipeline, "run_structured")
        assert callable(pipeline.run_structured)

    def test_rag_pipeline_no_streaming_method(self):
        """测试 RAG Pipeline 已删除 run_streaming 方法"""
        config_loader = ConfigLoader()
        store_manager = StoreManager()
        llm_generator = LLMGenerator(config_loader.get_llm_config())

        pipeline = RAGPipeline(
            store_manager=store_manager,
            generator=llm_generator,
        )

        # run_streaming 方法应该不存在
        assert not hasattr(pipeline, "run_streaming")


class TestSourceRef:
    """测试 SourceRef 数据结构"""

    def test_source_ref_creation(self):
        """测试 SourceRef 创建"""
        from src.pipeline.rag import SourceRef

        ref = SourceRef(
            filename="test.txt",
            filepath="/test.txt",
            chunk_index=0,
            content="测试内容"
        )

        assert ref.filename == "test.txt"
        assert ref.filepath == "/test.txt"
        assert ref.chunk_index == 0
        assert ref.content == "测试内容"

    def test_source_ref_default_content(self):
        """测试 SourceRef 默认 content"""
        from src.pipeline.rag import SourceRef

        ref = SourceRef(
            filename="test.txt",
            filepath="/test.txt",
            chunk_index=0
        )

        assert ref.content == ""


class TestRAGResult:
    """测试 RAGResult 数据结构"""

    def test_rag_result_creation(self):
        """测试 RAGResult 创建"""
        from src.pipeline.rag import RAGResult, SourceRef

        sources = [
            SourceRef(filename="test.txt", filepath="/test.txt", chunk_index=0)
        ]
        result = RAGResult(
            answer="测试回答",
            sources=sources,
            question="测试问题"
        )

        assert result.answer == "测试回答"
        assert len(result.sources) == 1
        assert result.question == "测试问题"


def test_imports():
    """测试所有必要的 import 正常"""
    from src.pipeline.react import ReActEngine
    from src.pipeline.rag import RAGPipeline, RAGResult, SourceRef
    from src.prompt.builder import PromptBuilder, REACT_SYSTEM_PROMPT
    from src.config.loader import ConfigLoader, ReactConfig
    from src.tools.registry import ToolRegistry
    from src.tools.base import BaseTool, ToolResult

    print("[PASS] test_imports")


def test_no_query_transformer_imports():
    """测试已删除的模块不再被导入"""
    # 确保 src.query 模块不存在
    import importlib
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("src.query")

    # 确保 src.tools.validator 模块不存在
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("src.tools.validator")

    print("[PASS] test_no_query_transformer_imports")


if __name__ == "__main__":
    # 运行所有测试
    pytest.main([__file__, "-v"])
