"""ReAct 引擎适配器，将 chunk 解析为结构化 SSE 事件"""

import logging
import re
from typing import Generator

from src.api.models import SSEEvent
from src.generator.llm import ChatMessage
from src.pipeline.react import ReActEngine

logger = logging.getLogger(__name__)

# 工具调用开始模式：⚙ tool_name(params)
TOOL_CALL_PATTERN = re.compile(r"^⚙\s+(\w+)\((.*?)\)\s*$")

# 工具调用成功模式：✓ tool_name Xs
TOOL_RESULT_SUCCESS_PATTERN = re.compile(r"^✓\s+(\w+)\s+([\d.]+)s\s*$")

# 工具调用失败模式：✗ tool_name Xs error
TOOL_RESULT_ERROR_PATTERN = re.compile(r"^✗\s+(\w+)\s+([\d.]+)s\s+(.+)$")


class EngineAdapter:
    """ReAct 引擎适配器，将 ReActEngine.run() 的 yield chunk 解析为结构化 SSE 事件"""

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
            # 用于累积当前 chunk 的内容
            buffer = ""

            for chunk in self.engine.run(question, history):
                buffer += chunk

                # 尝试解析完整的行
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    line = line.strip()

                    if not line:
                        continue

                    # 解析工具调用开始
                    tool_call_match = TOOL_CALL_PATTERN.match(line)
                    if tool_call_match:
                        tool_name = tool_call_match.group(1)
                        params_str = tool_call_match.group(2)
                        params = self._parse_params(params_str)
                        yield SSEEvent(
                            type="tool_call",
                            content=line,
                            tool_name=tool_name,
                            params=params,
                        )
                        continue

                    # 解析工具调用成功
                    tool_success_match = TOOL_RESULT_SUCCESS_PATTERN.match(line)
                    if tool_success_match:
                        tool_name = tool_success_match.group(1)
                        elapsed = float(tool_success_match.group(2))
                        yield SSEEvent(
                            type="tool_result",
                            content=line,
                            tool_name=tool_name,
                            success=True,
                            elapsed=elapsed,
                        )
                        continue

                    # 解析工具调用失败
                    tool_error_match = TOOL_RESULT_ERROR_PATTERN.match(line)
                    if tool_error_match:
                        tool_name = tool_error_match.group(1)
                        elapsed = float(tool_error_match.group(2))
                        error = tool_error_match.group(3)
                        yield SSEEvent(
                            type="tool_result",
                            content=line,
                            tool_name=tool_name,
                            success=False,
                            elapsed=elapsed,
                        )
                        continue

                    # 其他文本：根据 show_thought 参数决定类型
                    event_type = "thought" if show_thought else "answer"
                    yield SSEEvent(type=event_type, content=line)

            # 处理 buffer 中剩余的内容
            if buffer.strip():
                event_type = "thought" if show_thought else "answer"
                yield SSEEvent(type=event_type, content=buffer.strip())

            # 发送完成事件
            yield SSEEvent(type="done", content="")

        except Exception as e:
            logger.error(f"ReAct 引擎执行失败: {e}")
            yield SSEEvent(type="error", content=str(e))

    def _parse_params(self, params_str: str) -> dict:
        """
        解析工具参数字符串

        Args:
            params_str: 参数字符串，如 "query='问题', top_k=5"

        Returns:
            解析后的参数字典
        """
        params = {}
        if not params_str:
            return params

        # 简单解析 key=value 格式
        # 处理 key='value' 和 key=value 格式
        for part in params_str.split(","):
            part = part.strip()
            if "=" in part:
                key, value = part.split("=", 1)
                key = key.strip()
                value = value.strip()

                # 去除引号
                if (value.startswith("'") and value.endswith("'")) or (
                    value.startswith('"') and value.endswith('"')
                ):
                    value = value[1:-1]
                # 尝试转换数字
                elif value.isdigit():
                    value = int(value)
                elif value.replace(".", "").isdigit():
                    value = float(value)
                # 布尔值
                elif value.lower() in ("true", "false"):
                    value = value.lower() == "true"

                params[key] = value

        return params
