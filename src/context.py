"""共享上下文模块，解决 REPL 与工具层的信息隔离问题"""

from dataclasses import dataclass


@dataclass
class SharedContext:
    """REPL 与工具层共享的运行时上下文"""

    last_question: str = ""
    last_answer: str = ""
