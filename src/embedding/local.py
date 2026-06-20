"""本地 Embedding 实现"""

import os

from langchain_huggingface import HuggingFaceEmbeddings

from src.embedding.base import BaseEmbedding, EmbeddingConfig


class LocalEmbedding(BaseEmbedding):
    """使用 LangChain HuggingFaceEmbeddings 加载本地模型"""

    def __init__(self, config: EmbeddingConfig):
        """
        初始化本地 Embedding

        Args:
            config: Embedding 配置
        """
        self.config = config
        self._embeddings = None
        self._dimension = None

    def _load_model(self) -> HuggingFaceEmbeddings:
        """懒加载模型"""
        if self._embeddings is not None:
            return self._embeddings

        model_path = self.config.model_path

        # 检查模型路径是否存在
        if not os.path.exists(model_path):
            raise FileNotFoundError(
                f"模型文件不存在: {model_path}\n"
                f"请先下载模型到该目录：\n"
                f"  1. 从 HuggingFace 下载: https://huggingface.co/BAAI/bge-small-zh-v1.5\n"
                f"  2. 或使用 huggingface-cli: huggingface-cli download BAAI/bge-small-zh-v1.5 --local-dir {model_path}"
            )

        self._embeddings = HuggingFaceEmbeddings(
            model_name=model_path,
            model_kwargs={"device": self.config.device},
            encode_kwargs={
                "normalize_embeddings": True,
                "batch_size": self.config.batch_size,
            },
        )

        return self._embeddings

    def embed(self, text: str) -> list[float]:
        """
        将单条文本转换为向量

        Args:
            text: 输入文本

        Returns:
            向量列表
        """
        embeddings = self._load_model()
        return embeddings.embed_query(text)

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """
        批量将文本转换为向量

        Args:
            texts: 输入文本列表

        Returns:
            向量列表
        """
        if not texts:
            return []

        embeddings = self._load_model()
        return embeddings.embed_documents(texts)

    def dimension(self) -> int:
        """
        返回向量维度

        Returns:
            向量维度
        """
        if self._dimension is None:
            self._dimension = len(self.embed("test"))
        return self._dimension
