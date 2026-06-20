"""工具模块"""

# 基础模块直接导入
from src.tools.base import BaseTool, ToolResult
from src.tools.registry import ToolRegistry

# 工具类使用延迟导入，避免触发不必要的依赖
def __getattr__(name):
    if name == "KnowledgeQueryTool":
        from src.tools.knowledge_query import KnowledgeQueryTool
        return KnowledgeQueryTool
    elif name == "KnowledgeSaveTool":
        from src.tools.knowledge_save import KnowledgeSaveTool
        return KnowledgeSaveTool
    elif name == "WebSearchTool":
        from src.tools.web_search import WebSearchTool
        return WebSearchTool
    elif name == "SystemInfoTool":
        from src.tools.system_info import SystemInfoTool
        return SystemInfoTool
    elif name == "KnowledgeIngestTool":
        from src.tools.knowledge_ingest import KnowledgeIngestTool
        return KnowledgeIngestTool
    elif name == "KnowledgeDeleteTool":
        from src.tools.knowledge_delete import KnowledgeDeleteTool
        return KnowledgeDeleteTool
    elif name == "KnowledgeListTool":
        from src.tools.knowledge_list import KnowledgeListTool
        return KnowledgeListTool
    elif name == "KnowledgeStatsTool":
        from src.tools.knowledge_stats import KnowledgeStatsTool
        return KnowledgeStatsTool
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "BaseTool",
    "ToolResult",
    "ToolRegistry",
    "KnowledgeQueryTool",
    "KnowledgeSaveTool",
    "WebSearchTool",
    "SystemInfoTool",
    "KnowledgeIngestTool",
    "KnowledgeDeleteTool",
    "KnowledgeListTool",
    "KnowledgeStatsTool",
]
