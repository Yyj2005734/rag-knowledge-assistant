"""知识库删除工具"""

import os

from src.manifest import ManifestManager
from src.manager.store_manager import StoreManager
from src.tools.base import BaseTool, ToolResult


class KnowledgeDeleteTool(BaseTool):
    """删除知识库中指定文件的所有数据"""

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
        return "knowledge_delete"

    @property
    def description(self) -> str:
        return "删除知识库中指定文件的所有数据"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "filename": {
                    "type": "string",
                    "description": "要删除的文件名（支持部分匹配），传 '*' 删除所有文件"
                }
            },
            "required": ["filename"]
        }

    def execute(self, filename: str) -> ToolResult:
        """
        执行删除操作

        Args:
            filename: 要删除的文件名

        Returns:
            ToolResult
        """
        from src.utils.path_utils import normalize_path, paths_match

        manifest = ManifestManager()
        all_files = manifest.list_all()

        # 通配符 * 匹配所有文件
        if filename == "*":
            matched_files = list(all_files.keys())
        else:
            # 查找匹配的文件（原有逻辑）
            matched_files = []
            for filepath in all_files.keys():
                basename = os.path.basename(filepath)
                # 精确匹配或部分匹配
                if (filename == filepath or
                    filename == basename or
                    filename in basename or
                    paths_match(filename, filepath)):
                    matched_files.append(filepath)

        if not matched_files:
            return ToolResult(
                success=False,
                output="",
                error=f"未找到匹配的文件: {filename}"
            )

        # 删除匹配的文件
        deleted_chunks = 0
        deleted_files = []

        for filepath in matched_files:
            try:
                # 删除向量数据和 BM25 数据
                chunks_deleted = self._store_manager.delete_file(filepath)
                deleted_chunks += chunks_deleted

                # 删除 manifest 条目
                manifest.remove(filepath)

                deleted_files.append({
                    "filepath": filepath,
                    "chunks": chunks_deleted
                })
            except Exception as e:
                return ToolResult(
                    success=False,
                    output="",
                    error=f"删除文件失败 {filepath}: {str(e)}"
                )

        # 构建输出
        output = f"成功删除 {len(deleted_files)} 个文件\n"
        output += f"共删除 {deleted_chunks} 个分块\n\n"
        output += "删除详情:"
        for item in deleted_files:
            output += f"\n- {os.path.basename(item['filepath'])}: {item['chunks']} 块"

        return ToolResult(
            success=True,
            output=output,
            metadata={
                "deleted_files": deleted_files,
                "total_chunks": deleted_chunks
            }
        )
