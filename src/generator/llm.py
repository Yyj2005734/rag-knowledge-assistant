"""LLM 生成器实现"""

from dataclasses import dataclass
from typing import Generator

from openai import OpenAI

from src.config.loader import LLMConfig


@dataclass
class ChatMessage:
    """对话消息结构"""
    role: str      # "system" | "user" | "assistant"
    content: str   # 消息内容


class LLMGenerator:
    """LLM 生成器，封装 OpenAI 兼容 API 调用"""

    def __init__(self, config: LLMConfig):
        """
        初始化 LLM 生成器

        Args:
            config: LLM 配置
        """
        self.config = config
        self.client = OpenAI(
            base_url=config.base_url,
            api_key=config.api_key or "dummy"  # 某些 API 不需要 key
        )

    def generate(
        self,
        messages: list[ChatMessage],
        stream: bool = True
    ) -> Generator[str, None, None]:
        """
        生成回答

        Args:
            messages: 对话消息列表
            stream: 是否流式输出

        Yields:
            生成的文本片段
        """
        # 转换为 API 格式
        api_messages = [{"role": msg.role, "content": msg.content} for msg in messages]

        try:
            response = self.client.chat.completions.create(
                model=self.config.model,
                messages=api_messages,
                max_tokens=self.config.max_tokens,
                stream=stream
            )

            if stream:
                for chunk in response:
                    if chunk.choices and chunk.choices[0].delta.content:
                        yield chunk.choices[0].delta.content
            else:
                yield response.choices[0].message.content

        except Exception as e:
            error_msg = f"LLM API 调用失败: {e}"
            if "401" in str(e) or "authentication" in str(e).lower():
                error_msg = "API 密钥无效或未设置，请检查 LLM_API_KEY 环境变量或配置文件"
            elif "429" in str(e):
                error_msg = "API 请求频率超限，请稍后再试"
            elif "connection" in str(e).lower():
                error_msg = f"无法连接到 LLM API: {self.config.base_url}"
            raise RuntimeError(error_msg) from e
