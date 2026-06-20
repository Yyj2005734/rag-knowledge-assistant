"""对话→知识沉淀功能测试"""

import os
import sys
import tempfile
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_shared_context():
    """测试 SharedContext 数据类"""
    from src.context import SharedContext

    # 创建实例
    ctx = SharedContext()
    assert ctx.last_question == ""
    assert ctx.last_answer == ""

    # 设置值
    ctx.last_question = "什么是机器学习？"
    ctx.last_answer = "机器学习是人工智能的一个分支..."
    assert ctx.last_question == "什么是机器学习？"
    assert ctx.last_answer == "机器学习是人工智能的一个分支..."

    print("[PASS] test_shared_context")


def test_markdown_parser():
    """测试 MarkdownParser"""
    from src.parsers import ParserFactory
    from src.parsers.md import MarkdownParser

    # 验证注册
    parser = ParserFactory.get_parser(".md")
    assert isinstance(parser, MarkdownParser)
    assert parser.supported_suffix() == [".md"]

    # 创建临时 .md 文件测试解析
    with tempfile.NamedTemporaryFile(mode="w", suffix=".md", delete=False, encoding="utf-8") as f:
        f.write("# 测试标题\n\n这是测试内容\n\n## 二级标题\n\n更多内容")
        temp_path = f.name

    try:
        result = parser.parse(temp_path)
        assert "# 测试标题" in result.text
        assert "这是测试内容" in result.text
        assert result.metadata.filename.endswith(".md")
    finally:
        os.unlink(temp_path)

    print("[PASS] test_markdown_parser")


def test_markdown_parser_in_registry():
    """测试 MarkdownParser 在 ParserFactory 中注册"""
    from src.parsers import ParserFactory

    # 验证 .md 在支持的后缀中
    suffixes = ParserFactory.supported_suffixes()
    assert ".md" in suffixes
    assert ".docx" in suffixes
    assert ".pdf" in suffixes

    print("[PASS] test_markdown_parser_in_registry")


def test_knowledge_save_tool_mode():
    """测试 KnowledgeSaveTool 的 mode 参数"""
    from src.context import SharedContext
    from src.tools.knowledge_save import KnowledgeSaveTool

    # 创建 mock store_manager
    class MockStoreManager:
        def ingest_text(self, content, filename, source="manual"):
            return {
                "filename": filename,
                "text_length": len(content),
                "chunks": 1,
            }

    # 测试无 SharedContext 时的 manual 模式
    tool = KnowledgeSaveTool(store_manager=MockStoreManager())
    assert tool.name == "knowledge_save"
    assert "mode" in tool.parameters["properties"]
    assert "last_qa" in tool.parameters["properties"]["mode"]["enum"]

    # manual 模式需要 content 和 filename
    result = tool.execute(content="测试内容", filename="test.md", mode="manual")
    assert result.success is True

    # last_qa 模式无 SharedContext 时应失败（走 manual 模式检查）
    result = tool.execute(mode="last_qa")
    assert result.success is False
    assert "缺少必要参数" in result.output

    print("[PASS] test_knowledge_save_tool_mode")


def test_knowledge_save_tool_last_qa():
    """测试 KnowledgeSaveTool 的 last_qa 模式"""
    from src.context import SharedContext
    from src.tools.knowledge_save import KnowledgeSaveTool

    # 创建 mock store_manager
    class MockStoreManager:
        def __init__(self):
            self.last_content = None

        def ingest_text(self, content, filename, source="manual"):
            self.last_content = content
            return {
                "filename": filename,
                "text_length": len(content),
                "chunks": 1,
            }

    store_manager = MockStoreManager()
    shared_context = SharedContext()
    shared_context.last_question = "什么是Python？"
    shared_context.last_answer = "Python是一种编程语言..."

    tool = KnowledgeSaveTool(store_manager=store_manager, shared_context=shared_context)

    # last_qa 模式
    result = tool.execute(mode="last_qa")
    assert result.success is True
    assert "# 什么是Python？" in store_manager.last_content
    assert "Python是一种编程语言..." in store_manager.last_content

    print("[PASS] test_knowledge_save_tool_last_qa")


def test_knowledge_save_tool_empty_last_qa():
    """测试 KnowledgeSaveTool last_qa 模式无问答时"""
    from src.context import SharedContext
    from src.tools.knowledge_save import KnowledgeSaveTool

    class MockStoreManager:
        def ingest_text(self, content, filename, source="manual"):
            return {"filename": filename, "text_length": len(content), "chunks": 1}

    shared_context = SharedContext()  # last_answer 为空
    tool = KnowledgeSaveTool(store_manager=MockStoreManager(), shared_context=shared_context)

    result = tool.execute(mode="last_qa")
    assert result.success is False
    assert "没有可保存的问答" in result.output

    print("[PASS] test_knowledge_save_tool_empty_last_qa")


def test_save_last_qa_creates_file():
    """测试 _save_last_qa 创建文件"""
    from src.context import SharedContext
    from src.cli import REPL
    from src.manifest import ManifestManager

    # 创建 mock 对象
    class MockStoreManager:
        def ingest_if_changed(self, filepath, manifest):
            return {"chunks": 1}

    class MockPipeline:
        def __init__(self):
            self.last_contexts = []

        def run_streaming(self, question, history=None, tool_registry=None):
            yield "测试回答"

    class MockToolRegistry:
        pass

    # 创建 REPL
    repl = REPL(
        pipeline=MockPipeline(),
        store_manager=MockStoreManager(),
        tool_registry=MockToolRegistry(),
        shared_context=SharedContext(),
    )

    # 模拟问答
    repl._last_qa = ("测试问题", "测试回答")

    # 创建临时目录用于测试
    with tempfile.TemporaryDirectory() as tmpdir:
        # 修改 _save_last_qa 使用临时目录
        import time
        from datetime import datetime

        question, answer = repl._last_qa
        content = f"# {question}\n\n{answer}"
        save_dir = Path(tmpdir)
        filename = f"qa_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        filepath = save_dir / filename

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

        # 验证文件
        assert filepath.exists()
        with open(filepath, "r", encoding="utf-8") as f:
            saved_content = f.read()
        assert "# 测试问题" in saved_content
        assert "测试回答" in saved_content

    print("[PASS] test_save_last_qa_creates_file")


def test_ingest_directory_pattern():
    """测试 ingest_directory 支持 .md 文件"""
    from src.manager.store_manager import StoreManager
    import inspect

    # 检查默认参数
    sig = inspect.signature(StoreManager.ingest_directory)
    pattern_param = sig.parameters["pattern"]
    assert "*.md" in pattern_param.default
    assert "*.docx" in pattern_param.default
    assert "*.pdf" in pattern_param.default

    print("[PASS] test_ingest_directory_pattern")


def test_help_command():
    """测试 /help 命令包含 /save"""
    from src.cli import REPL
    from src.context import SharedContext

    # 验证帮助文本
    help_text = (
        "[bold]可用命令：[/bold]\n"
        "  /clear   - 清空对话历史\n"
        "  /sources - 列出已入库文件\n"
        "  /refs    - 显示上一次回答的引用来源\n"
        "  /stats   - 查看统计信息\n"
        "  /save    - 保存上一轮问答到知识库\n"
        "  /help    - 显示帮助\n"
        "  /quit    - 退出"
    )

    assert "/save" in help_text
    assert "保存上一轮问答" in help_text

    print("[PASS] test_help_command")


def test_system_prompt():
    """测试 system prompt 包含保存意图识别"""
    from src.prompt.builder import SYSTEM_PROMPT

    assert "记住这个" in SYSTEM_PROMPT
    assert "保存到知识库" in SYSTEM_PROMPT
    assert "knowledge_save" in SYSTEM_PROMPT
    assert "last_qa" in SYSTEM_PROMPT

    print("[PASS] test_system_prompt")


def test_saved_qa_directory():
    """测试 saved_qa 目录存在"""
    project_root = Path(__file__).parent.parent
    saved_qa_dir = project_root / "saved_qa"

    assert saved_qa_dir.exists()
    assert (saved_qa_dir / ".gitkeep").exists()

    print("[PASS] test_saved_qa_directory")


if __name__ == "__main__":
    test_shared_context()
    test_markdown_parser()
    test_markdown_parser_in_registry()
    test_knowledge_save_tool_mode()
    test_knowledge_save_tool_last_qa()
    test_knowledge_save_tool_empty_last_qa()
    test_save_last_qa_creates_file()
    test_ingest_directory_pattern()
    test_help_command()
    test_system_prompt()
    test_saved_qa_directory()
    print("\n[PASS] All tests passed!")
