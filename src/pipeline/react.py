"""ReAct 推理引擎"""

import json
import logging
import time
from typing import Generator

from src.generator.llm import ChatMessage, LLMGenerator
from src.manager.store_manager import StoreManager
from src.pipeline.rag import RAGPipeline
from src.prompt.builder import PromptBuilder
from src.tools.registry import ToolRegistry
from src.vectorstore.base import SearchResult

logger = logging.getLogger(__name__)


class ReActEngine:
    """ReAct 推理引擎，包装 RAGPipeline 提供多轮工具调用能力"""

    def __init__(
        self,
        pipeline: RAGPipeline,
        tool_registry: ToolRegistry,
        max_tool_calls: int = 3,
        fast_path_threshold: float = 0.7,
    ):
        """
        初始化 ReAct 引擎

        Args:
            pipeline: RAG Pipeline 实例
            tool_registry: 工具注册中心
            max_tool_calls: 最大工具调用轮数
            fast_path_threshold: 快速路径分数阈值
        """
        self.pipeline = pipeline
        self.tool_registry = tool_registry
        self.max_tool_calls = max_tool_calls
        self.fast_path_threshold = fast_path_threshold
        self.last_contexts: list[SearchResult] = []

    @property
    def generator(self) -> LLMGenerator:
        """获取 LLM 生成器"""
        return self.pipeline.generator

    def run(
        self,
        question: str,
        history: list[ChatMessage] | None = None,
    ) -> Generator[str, None, None]:
        """
        执行 ReAct 推理

        Args:
            question: 用户问题
            history: 对话历史

        Yields:
            流式文本片段
        """
        # 1. 本地知识库检索
        contexts = self.pipeline.store_manager.query(question, top_k=5)
        self.last_contexts = contexts
        self.pipeline.last_contexts = contexts

        # 2. 快速路径判断
        if contexts and contexts[0].score >= self.fast_path_threshold:
            # 高置信度结果，直接走 RAG 生成
            messages = PromptBuilder.build(question, contexts)
            if history:
                messages = messages[:1] + history + messages[1:]
            yield from self.generator.generate(messages, stream=True)
            return

        # 3. ReAct 循环
        messages = PromptBuilder.build_react_system(
            self.tool_registry, contexts
        )

        # 插入对话历史
        if history:
            messages = messages[:1] + history + messages[1:]

        # 添加用户问题
        messages.append(ChatMessage(role="user", content=question))

        # 转换为 API 格式
        api_messages = [
            {"role": msg.role, "content": msg.content} for msg in messages
        ]

        # 获取工具 schema
        tools = self.tool_registry.to_function_schema()

        # ReAct 循环
        for turn in range(self.max_tool_calls):
            try:
                # 调用 LLM
                response = self.generator.client.chat.completions.create(
                    model=self.generator.config.model,
                    messages=api_messages,
                    tools=tools,
                    tool_choice="auto",
                    max_tokens=self.generator.config.max_tokens,
                    stream=True,
                )

                # 收集响应
                full_content = ""
                tool_calls: dict[int, dict] = {}

                for chunk in response:
                    if chunk.choices and chunk.choices[0].delta:
                        delta = chunk.choices[0].delta

                        # 收集文本内容（Thought）
                        if delta.content:
                            full_content += delta.content
                            yield delta.content

                        # 收集工具调用
                        if delta.tool_calls:
                            for tc in delta.tool_calls:
                                idx = tc.index if tc.index is not None else 0
                                if idx not in tool_calls:
                                    tool_calls[idx] = {
                                        "id": "",
                                        "name": "",
                                        "arguments": "",
                                    }
                                if tc.id:
                                    tool_calls[idx]["id"] = tc.id
                                if tc.function:
                                    if tc.function.name:
                                        tool_calls[idx]["name"] = tc.function.name
                                    if tc.function.arguments:
                                        tool_calls[idx]["arguments"] += (
                                            tc.function.arguments
                                        )

                # 如果没有工具调用，这就是最终 Answer
                if not tool_calls:
                    return

                # 处理工具调用
                # 添加 assistant 消息（包含 tool_calls）
                assistant_message = {
                    "role": "assistant",
                    "content": full_content or None,
                    "tool_calls": [
                        {
                            "id": tc_data["id"],
                            "type": "function",
                            "function": {
                                "name": tc_data["name"],
                                "arguments": tc_data["arguments"],
                            },
                        }
                        for tc_data in tool_calls.values()
                    ],
                }
                api_messages.append(assistant_message)

                # 执行每个工具调用
                for tc_data in tool_calls.values():
                    tool_call_id = tc_data["id"]
                    tool_name = tc_data["name"]
                    try:
                        arguments = (
                            json.loads(tc_data["arguments"])
                            if tc_data["arguments"]
                            else {}
                        )
                    except json.JSONDecodeError:
                        arguments = {}

                    # 显示工具调用
                    params_str = ", ".join(
                        f"{k}={v}" for k, v in arguments.items()
                    )
                    yield f"\n⚙ {tool_name}({params_str})\n"

                    # 执行工具
                    tool = self.tool_registry.get(tool_name)
                    if tool:
                        start_time = time.time()
                        result = tool.execute(**arguments)
                        elapsed = round(time.time() - start_time, 1)

                        if not result.error:
                            yield f"✓ {tool_name}  {elapsed}s\n"
                        else:
                            yield f"✗ {tool_name}  {elapsed}s  {result.error}\n"

                        # 添加工具结果
                        tool_content = (
                            result.output if not result.error else f"工具执行失败: {result.error}"
                        )
                    else:
                        tool_content = f"工具不存在: {tool_name}"
                        yield f"✗ {tool_name}  工具不存在\n"

                    api_messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tool_call_id,
                            "content": tool_content,
                        }
                    )

            except Exception as e:
                yield f"\nLLM 调用失败: {e}\n"
                return

        # 4. 达到最大轮数，强制回答
        yield "\n"
        api_messages.append(
            {
                "role": "user",
                "content": "请根据已有信息直接回答问题。",
            }
        )

        try:
            response = self.generator.client.chat.completions.create(
                model=self.generator.config.model,
                messages=api_messages,
                max_tokens=self.generator.config.max_tokens,
                stream=True,
            )

            for chunk in response:
                if chunk.choices and chunk.choices[0].delta:
                    if chunk.choices[0].delta.content:
                        yield chunk.choices[0].delta.content
        except Exception as e:
            yield f"\nLLM 调用失败: {e}\n"
