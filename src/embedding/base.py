"""Embedding 抽象基类"""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class EmbeddingConfig:
    """Embedding 配置"""
    provider: str = "local"         # 提供商，"local" 或 "openai"
    model_path: str = "models/bge-small-zh-v1.5"  # 本地模型路径
    batch_size: int = 32            # 批处理大小
    device: str = "cpu"             # 设备，"cpu" 或 "cuda"


class BaseEmbedding(ABC):
    """Embedding 抽象基类"""

    @abstractmethod
    def embed(self, text: str) -> list[float]:
        """
        将单条文本转换为向量

        Args:
            text: 输入文本

        Returns:
            向量列表
        """
        pass

    @abstractmethod
    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """
        批量将文本转换为向量

        Args:
            texts: 输入文本列表

        Returns:
            向量列表
        """
        pass

    @abstractmethod
    def dimension(self) -> int:
        """
        返回向量维度

        Returns:
            向量维度
        """
        pass
