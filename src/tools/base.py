"""工具抽象基类和数据结构"""

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from rich.console import Console


@dataclass
class ToolResult:
    """工具执行结果"""

    success: bool  # 执行是否成功
    output: str  # 工具返回的文本
    error: str | None = None  # 失败时的错误信息
    metadata: dict = field(default_factory=dict)  # 附加信息
    elapsed: float = 0.0  # 执行耗时（秒）


class BaseTool(ABC):
    """工具抽象基类"""

    def __init__(self) -> None:
        self._console = Console()

    @property
    @abstractmethod
    def name(self) -> str:
        """工具名"""
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        """工具描述（给 LLM 看的）"""
        ...

    @property
    @abstractmethod
    def parameters(self) -> dict:
        """参数 schema（JSON Schema 格式）"""
        ...

    @abstractmethod
    def execute(self, **kwargs) -> ToolResult:
        """执行工具"""
        ...

    def run(self, **kwargs) -> ToolResult:
        """包装执行方法，自动计时 + 终端显示"""
        # 打印调用信息
        args_str = ", ".join(
            f'{k}="{v}"' if isinstance(v, str) else f"{k}={v}"
            for k, v in kwargs.items()
        )
        self._console.print(f"  [dim]⚙ {self.name}({args_str})[/dim]")

        # 计时执行
        start_time = time.time()
        try:
            result = self.execute(**kwargs)
        except Exception as e:
            result = ToolResult(
                success=False,
                output="",
                error=str(e),
            )
        result.elapsed = round(time.time() - start_time, 1)

        # 打印结果
        if result.error:
            self._console.print(
                f"  [dim]✗ {self.name}  {result.elapsed}s  {result.error}[/dim]"
            )
        else:
            self._console.print(f"  [dim]✓ {self.name}  {result.elapsed}s[/dim]")

        return result
