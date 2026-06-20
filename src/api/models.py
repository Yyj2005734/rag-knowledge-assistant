"""Pydantic 数据模型"""

from pydantic import BaseModel


class SSEEvent(BaseModel):
    """SSE 事件"""
    type: str
    content: str = ""
    tool_name: str | None = None
    params: dict | None = None
    success: bool | None = None
    elapsed: float | None = None
    error: str | None = None

    def to_dict(self) -> dict:
        """转换为字典"""
        if self.type == "done":
            return {"type": "done"}

        result = {"type": self.type}
        if self.content:
            result["content"] = self.content
        if self.tool_name:
            result["tool_name"] = self.tool_name
        if self.params:
            result["params"] = self.params
        if self.success is not None:
            result["success"] = self.success
        if self.elapsed is not None:
            result["elapsed"] = self.elapsed
        if self.error:
            result["error"] = self.error
        return result
