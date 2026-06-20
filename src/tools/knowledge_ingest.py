"""知识库导入工具"""

import os
from glob import glob

from src.manifest import ManifestManager
from src.manager.store_manager import StoreManager
from src.tools.base import BaseTool, ToolResult


class KnowledgeIngestTool(BaseTool):
    """导入文件或目录到知识库，自动检查去重"""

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
        return "knowledge_ingest"

    @property
    def description(self) -> str:
        return "导入文件或目录到知识库，自动检查去重"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "文件或目录路径"
                },
                "pattern": {
                    "type": "string",
                    "description": "目录模式匹配，默认 *.docx|*.pdf|*.md",
                    "default": "*.docx|*.pdf|*.md"
                }
            },
            "required": ["path"]
        }

    def execute(self, path: str, pattern: str = "*.docx|*.pdf|*.md") -> ToolResult:
        """
        执行导入操作

        Args:
            path: 文件或目录路径
            pattern: 文件匹配模式

        Returns:
            ToolResult
        """
        from src.utils.path_utils import normalize_path

        # 统一路径
        path = normalize_path(path)

        # 检查路径是否存在
        if not os.path.exists(path):
            return ToolResult(
                success=False,
                output="",
                error=f"路径不存在: {path}"
            )

        manifest = ManifestManager()

        # 如果是文件，直接导入
        if os.path.isfile(path):
            result = self._store_manager.ingest_if_changed(path, manifest)
            if result.get("status") == "skipped":
                output = f"文件已存在且未更改，跳过导入: {os.path.basename(path)}"
            elif "error" in result:
                return ToolResult(
                    success=False,
                    output="",
                    error=f"导入失败: {result['error']}"
                )
            else:
                output = (
                    f"导入成功\n"
                    f"文件: {os.path.basename(path)}\n"
                    f"分块数: {result.get('chunks', 0)}\n"
                    f"耗时: {result.get('elapsed', 0)}s"
                )
            return ToolResult(success=True, output=output, metadata=result)

        # 如果是目录，批量导入
        if not os.path.isdir(path):
            return ToolResult(
                success=False,
                output="",
                error=f"无效路径: {path}"
            )

        result = self._store_manager.ingest_directory(path, pattern, manifest)

        output = (
            f"批量导入完成\n"
            f"总文件数: {result['total_files']}\n"
            f"成功: {result['success']}\n"
            f"跳过: {result['skipped']}\n"
            f"失败: {result['failed']}\n"
            f"总分块数: {result['total_chunks']}\n"
            f"耗时: {result['total_elapsed']}s"
        )

        # 添加失败详情
        failed_details = [d for d in result.get("details", []) if "error" in d]
        if failed_details:
            output += "\n\n失败详情:"
            for detail in failed_details[:5]:  # 最多显示 5 个
                output += f"\n- {os.path.basename(detail['filepath'])}: {detail['error']}"

        return ToolResult(success=True, output=output, metadata=result)
