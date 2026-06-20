"""VectorStore 抽象基类"""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from src.metadata.extractor import DocumentMeta


@dataclass
class StoreConfig:
    """向量存储配置"""
    persist_dir: str = ".rag/vectorstore"      # 持久化目录
    collection_name: str = "knowledge_rag"     # 集合名称


@dataclass
class SearchResult:
    """检索结果"""
    content: str            # 文本块内容
    metadata: DocumentMeta  # 文档元数据
    chunk_index: int        # 块序号
    score: float            # 相似度分数（0-1，越高越相似）


class BaseVectorStore(ABC):
    """向量存储抽象基类"""

    @abstractmethod
    def add(
        self,
        texts: list[str],
        embeddings: list[list[float]],
        metadatas: list[DocumentMeta],
        chunk_indices: list[int]
    ) -> None:
        """
        将文本和向量入库

        Args:
            texts: 文本内容列表
            embeddings: 向量列表
            metadatas: 元数据列表
            chunk_indices: 块序号列表
        """
        pass

    @abstractmethod
    def search(
        self,
        query_embedding: list[float],
        top_k: int = 5,
        filter_metadata: dict | None = None
    ) -> list[SearchResult]:
        """
        向量检索

        Args:
            query_embedding: 查询向量
            top_k: 返回结果数量
            filter_metadata: 元数据过滤条件，如 {"suffix": ".docx", "filename": "xxx"}

        Returns:
            检索结果列表，按相似度降序排列
        """
        pass

    @abstractmethod
    def delete_by_source(self, filepath: str) -> int:
        """
        按文件路径删除文档

        Args:
            filepath: 文件路径

        Returns:
            删除的记录数
        """
        pass

    @abstractmethod
    def list_sources(self) -> list[str]:
        """
        列出所有已入库的文件路径

        Returns:
            文件路径列表
        """
        pass

    @abstractmethod
    def count(self) -> int:
        """
        返回向量库中的记录总数

        Returns:
            记录总数
        """
        pass
