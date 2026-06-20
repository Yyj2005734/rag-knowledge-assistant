"""知识库统计工具"""

from src.manager.store_manager import StoreManager
from src.tools.base import BaseTool, ToolResult


class KnowledgeStatsTool(BaseTool):
    """查看知识库统计信息"""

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
        return "knowledge_stats"

    @property
    def description(self) -> str:
        return "查看知识库统计信息"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {},
            "required": []
        }

    def execute(self) -> ToolResult:
        """
        执行统计查询

        Returns:
            ToolResult
        """
        stats = self._store_manager.stats()

        output = (
            f"知识库统计信息:\n\n"
            f"总分块数: {stats['total_chunks']}\n"
            f"总文件数: {stats['total_files']}\n"
            f"Embedding 提供者: {stats['embedding_provider']}\n"
            f"Embedding 维度: {stats['embedding_dimension']}\n"
            f"持久化目录: {stats['persist_dir']}\n"
            f"集合名称: {stats['collection_name']}"
        )

        return ToolResult(
            success=True,
            output=output,
            metadata=stats
        )
