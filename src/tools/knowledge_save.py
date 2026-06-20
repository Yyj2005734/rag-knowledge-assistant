"""知识库写入工具"""

from datetime import datetime

from src.context import SharedContext
from src.manager.store_manager import StoreManager
from src.tools.base import BaseTool, ToolResult


class KnowledgeSaveTool(BaseTool):
    """写入知识库工具"""

    def __init__(
        self, store_manager: StoreManager, shared_context: SharedContext = None
    ) -> None:
        """
        初始化工具

        Args:
            store_manager: StoreManager 实例
            shared_context: 共享上下文，用于获取最近一轮问答
        """
        super().__init__()
        self._store_manager = store_manager
        self._shared_context = shared_context

    @property
    def name(self) -> str:
        return "knowledge_save"

    @property
    def description(self) -> str:
        return (
            "将内容写入知识库。"
            "用户说'记住这个'或'保存到知识库'时，调用此工具且 mode='last_qa' "
            "可自动保存最近一轮问答。"
        )

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "content": {
                    "type": "string",
                    "description": "要保存的文本内容（mode='manual' 时必填）",
                },
                "filename": {
                    "type": "string",
                    "description": "文件名（mode='manual' 时必填，用于标识）",
                },
                "source": {
                    "type": "string",
                    "description": "来源标识",
                    "default": "manual",
                },
                "mode": {
                    "type": "string",
                    "description": (
                        "保存模式：'manual' 手动传入 content，"
                        "'last_qa' 自动保存最近一轮问答"
                    ),
                    "enum": ["manual", "last_qa"],
                    "default": "last_qa",
                },
            },
            "required": [],
        }

    def execute(
        self,
        content: str = "",
        filename: str = "",
        source: str = "manual",
        mode: str = "last_qa",
    ) -> ToolResult:
        """
        执行写入知识库

        Args:
            content: 文本内容
            filename: 文件名
            source: 来源标识
            mode: 保存模式

        Returns:
            ToolResult
        """
        # last_qa 模式：从共享上下文获取问答
        if mode == "last_qa" and self._shared_context:
            if self._shared_context.last_answer:
                question = self._shared_context.last_question
                answer = self._shared_context.last_answer
                content = f"# {question}\n\n{answer}"
                filename = f"qa_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
                source = "qa"
            else:
                return ToolResult(
                    success=False,
                    output="没有可保存的问答，请先进行一轮对话",
                    metadata={},
                )

        # manual 模式或 fallback：检查必要参数
        if not content or not filename:
            return ToolResult(
                success=False,
                output="缺少必要参数：content 和 filename",
                metadata={},
            )

        # 入库
        result = self._store_manager.ingest_text(
            content=content, filename=filename, source=source
        )

        output = (
            f"已成功写入知识库\n"
            f"文件名: {result['filename']}\n"
            f"分块数: {result['chunks']}\n"
            f"文本长度: {result['text_length']} 字符"
        )

        return ToolResult(success=True, output=output, metadata=result)
