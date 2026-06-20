"""工具注册中心"""

from src.tools.base import BaseTool


class ToolRegistry:
    """工具注册中心，维护工具池"""

    def __init__(self) -> None:
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        """
        注册工具

        Args:
            tool: 工具实例
        """
        self._tools[tool.name] = tool

    def get(self, name: str) -> BaseTool | None:
        """
        按名获取工具

        Args:
            name: 工具名

        Returns:
            工具实例，不存在时返回 None
        """
        return self._tools.get(name)

    def list_tools(self) -> list[BaseTool]:
        """
        列出所有工具

        Returns:
            工具列表
        """
        return list(self._tools.values())

    def to_function_schema(self) -> list[dict]:
        """
        导出为 OpenAI 兼容的 tools 数组格式

        Returns:
            OpenAI function calling 格式的 tools 数组
        """
        schemas = []
        for tool in self._tools.values():
            schemas.append({
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.parameters,
                },
            })
        return schemas
