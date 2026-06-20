"""知识库列表工具"""

import os

from src.manifest import ManifestManager
from src.tools.base import BaseTool, ToolResult


class KnowledgeListTool(BaseTool):
    """列出知识库中已导入的所有文件"""

    @property
    def name(self) -> str:
        return "knowledge_list"

    @property
    def description(self) -> str:
        return "列出知识库中已导入的所有文件"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {},
            "required": []
        }

    def execute(self) -> ToolResult:
        """
        执行列出文件操作

        Returns:
            ToolResult
        """
        manifest = ManifestManager()
        all_files = manifest.list_all()

        if not all_files:
            return ToolResult(
                success=True,
                output="知识库中暂无文件",
                metadata={"files": [], "total": 0}
            )

        # 构建输出
        output = f"知识库中共有 {len(all_files)} 个文件:\n"

        total_chunks = 0
        file_list = []

        for filepath, entry in all_files.items():
            filename = os.path.basename(filepath)
            chunks = entry.chunks
            ingested_at = entry.ingested_at
            total_chunks += chunks

            output += f"\n- {filename}"
            output += f"\n  分块数: {chunks}"
            output += f"\n  导入时间: {ingested_at}"

            file_list.append({
                "filename": filename,
                "filepath": filepath,
                "chunks": chunks,
                "ingested_at": ingested_at
            })

        output += f"\n\n总计: {len(all_files)} 个文件, {total_chunks} 个分块"

        return ToolResult(
            success=True,
            output=output,
            metadata={
                "files": file_list,
                "total": len(all_files),
                "total_chunks": total_chunks
            }
        )
