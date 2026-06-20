"""RAG Pipeline 编排器"""

import logging
from dataclasses import dataclass
from typing import Generator, Optional

from src.generator.llm import ChatMessage, LLMGenerator
from src.manager.store_manager import StoreManager
from src.prompt.builder import PromptBuilder
from src.vectorstore.base import SearchResult

logger = logging.getLogger(__name__)


@dataclass
class SourceRef:
    """来源引用"""

    filename: str
    filepath: str
    chunk_index: int
    content: str = ""


@dataclass
class RAGResult:
    """RAG 问答结果"""

    answer: str
    sources: list[SourceRef]
    question: str


class RAGPipeline:
    """RAG Pipeline，串联检索和生成"""

    def __init__(
        self,
        store_manager: StoreManager,
        generator: LLMGenerator,
    ):
        """
        初始化 RAG Pipeline

        Args:
            store_manager: 向量存储管理器
            generator: LLM 生成器
        """
        self.store_manager = store_manager
        self.generator = generator
        self.last_contexts: list[SearchResult] = []

    def run(
        self,
        question: str,
        top_k: int = 5,
    ) -> Generator[str, None, None]:
        """
        执行 RAG 问答

        Args:
            question: 用户问题
            top_k: 检索返回的文档块数量

        Yields:
            生成的文本片段
        """
        # 1. 检索相关文档
        contexts = self.store_manager.query(question, top_k=top_k)
        self.last_contexts = contexts

        # 2. 构建 Prompt
        messages = PromptBuilder.build(question, contexts)

        # 3. 流式生成回答
        yield from self.generator.generate(messages, stream=True)

    def run_structured(
        self,
        question: str,
        top_k: int = 5,
        history: Optional[list[ChatMessage]] = None,
    ) -> RAGResult:
        """
        执行 RAG 问答，返回结构化结果

        Args:
            question: 用户问题
            top_k: 检索返回的文档块数量
            history: 对话历史

        Returns:
            RAGResult 结构化结果
        """
        # 1. 检索相关文档
        contexts = self.store_manager.query(question, top_k=top_k)

        # 2. 构建 Prompt
        messages = PromptBuilder.build(question, contexts)

        # 3. 插入对话历史
        if history:
            # history 插入到 system prompt 之后、user message 之前
            messages = messages[:1] + history + messages[1:]

        # 4. 非流式生成回答
        answer_chunks = list(self.generator.generate(messages, stream=False))
        answer = "".join(answer_chunks)

        # 5. 提取来源引用
        sources = [
            SourceRef(
                filename=ctx.metadata.filename,
                filepath=ctx.metadata.filepath,
                chunk_index=ctx.chunk_index,
                content=ctx.content[:100],  # 保留前 100 字符作为摘要
            )
            for ctx in contexts
        ]

        return RAGResult(
            answer=answer,
            sources=sources,
            question=question,
        )
