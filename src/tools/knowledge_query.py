"""知识库查询工具"""

from src.manager.store_manager import StoreManager
from src.tools.base import BaseTool, ToolResult


class KnowledgeQueryTool(BaseTool):
    """查询知识库工具"""

    def __init__(self, store_manager: StoreManager) -> None:
        """
        初始化工具

        Args:
            store_manager: StoreManager 实例
        """
        super().__init__()
        self._store_manager = store_manager

    @property
    def name(self) -> str:
        return "knowledge_query"

    @property
    def description(self) -> str:
        return "查询本地知识库，检索与问题相关的文档内容"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "question": {
                    "type": "string",
                    "description": "查询问题"
                },
                "query": {
                    "type": "string",
                    "description": "查询问题（与 question 二选一）"
                },
                "top_k": {
                    "type": "integer",
                    "description": "返回结果数量，默认 5",
                    "default": 5
                }
            },
            "required": []
        }

    def execute(self, question: str = None, query: str = None, top_k: int = 5) -> ToolResult:
        """
        执行知识库查询

        Args:
            question: 查询问题（优先）
            query: 查询问题（兼容）
            top_k: 返回结果数量

        Returns:
            ToolResult
        """
        # 兼容 question 和 query 两个参数名
        search_text = question or query
        if not search_text:
            return ToolResult(
                success=False,
                output="",
                error="缺少查询参数，请提供 question 或 query"
            )

        # 查询知识库
        results = self._store_manager.query(search_text, top_k=top_k)

        if not results:
            return ToolResult(
                success=True,
                output="未找到相关知识库内容",
                metadata={"results": [], "count": 0}
            )

        # 拼接参考资料文本 + 来源列表
        context_parts = []
        sources = []

        for i, result in enumerate(results):
            source_ref = f"[来源: {result.metadata.filename} · 块 {result.chunk_index}]"
            context_parts.append(f"【{i+1}】{result.content}\n{source_ref}")
            sources.append({
                "filename": result.metadata.filename,
                "chunk_index": result.chunk_index,
                "score": result.score
            })

        output = "\n\n".join(context_parts)

        return ToolResult(
            success=True,
            output=output,
            metadata={
                "results": sources,
                "count": len(results)
            }
        )
