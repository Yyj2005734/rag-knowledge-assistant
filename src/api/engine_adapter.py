"""ReAct 引擎适配器，将 ReActEvent 解析为结构化 SSE 事件"""

import logging
from typing import Generator

from src.api.models import SSEEvent
from src.generator.llm import ChatMessage
from src.pipeline.react import ReActEngine, ReActEvent, ReActEventType

logger = logging.getLogger(__name__)


class EngineAdapter:
    """ReAct 引擎适配器，将 ReActEngine.run() 的 ReActEvent 转换为 SSE 事件"""

    def __init__(self, engine: ReActEngine):
        """
        初始化适配器

        Args:
            engine: ReAct 引擎实例
        """
        self.engine = engine

    def run_stream(
        self,
        question: str,
        history: list[ChatMessage] | None = None,
        show_thought: bool = False,
    ) -> Generator[SSEEvent, None, None]:
        """
        执行推理，yield 结构化 SSE 事件

        Args:
            question: 用户问题
            history: 对话历史
            show_thought: 是否推送 thought 事件

        Yields:
            SSEEvent 结构化事件
        """
        try:
            for event in self.engine.run(question, history):
                if event.type == ReActEventType.DONE:
                    yield SSEEvent(type="done")
                elif event.type == ReActEventType.TOOL_CALL:
                    params_str = ", ".join(
                        f"{k}={v}" for k, v in (event.tool_params or {}).items()
                    )
                    yield SSEEvent(
                        type="tool_call",
                        content=f"⚙ {event.tool_name}({params_str})",
                        tool_name=event.tool_name,
                        params=event.tool_params,
                    )
                elif event.type == ReActEventType.TOOL_RESULT:
                    if event.tool_success:
                        content = f"✓ {event.tool_name}  {event.tool_elapsed}s"
                    else:
                        content = f"✗ {event.tool_name}  {event.tool_elapsed}s  {event.content}"
                    yield SSEEvent(
                        type="tool_result",
                        content=content,
                        tool_name=event.tool_name,
                        success=event.tool_success,
                        elapsed=event.tool_elapsed,
                        error=event.content if not event.tool_success else None,
                    )
                elif event.type == ReActEventType.THOUGHT:
                    if show_thought:
                        yield SSEEvent(type="thought", content=event.content)
                elif event.type == ReActEventType.ANSWER:
                    yield SSEEvent(type="answer", content=event.content)
                elif event.type == ReActEventType.ERROR:
                    yield SSEEvent(type="error", content=event.content)

        except Exception as e:
            logger.error(f"ReAct 引擎执行失败: {e}")
            yield SSEEvent(type="error", content=str(e))
