"""BM25 关键词检索器"""

import logging

from rank_bm25 import BM25Okapi

from src.metadata.extractor import DocumentMeta
from src.retriever.tokenizer import JiebaTokenizer
from src.vectorstore.base import SearchResult

logger = logging.getLogger(__name__)


class BM25Retriever:
    """基于 rank_bm25 的关键词检索器"""

    def __init__(self) -> None:
        """初始化 BM25 检索器"""
        self._tokenizer = JiebaTokenizer()
        self._bm25: BM25Okapi | None = None
        self._documents: list[str] = []
        self._metadatas: list[dict] = []
        self._chunk_indices: list[int] = []

    def build_index(
        self,
        texts: list[str],
        metadatas: list[dict] | None = None,
        chunk_indices: list[int] | None = None,
    ) -> None:
        """
        从文本列表构建 BM25 索引

        Args:
            texts: 文本列表
            metadatas: 元数据列表（可选）
            chunk_indices: 块序号列表（可选）
        """
        self._documents = list(texts)
        self._metadatas = list(metadatas) if metadatas else [{} for _ in texts]
        self._chunk_indices = list(chunk_indices) if chunk_indices else list(range(len(texts)))

        self._rebuild_index()
        logger.info("BM25 索引构建完成，文档块数量: %d", len(texts))

    def add_texts(
        self,
        texts: list[str],
        metadatas: list[dict] | None = None,
        chunk_indices: list[int] | None = None,
    ) -> None:
        """
        追加文本到索引

        Args:
            texts: 文本列表
            metadatas: 元数据列表（可选）
            chunk_indices: 块序号列表（可选）
        """
        if not texts:
            return

        new_metadatas = list(metadatas) if metadatas else [{} for _ in texts]
        new_chunk_indices = list(chunk_indices) if chunk_indices else list(
            range(len(self._documents), len(self._documents) + len(texts))
        )

        self._documents.extend(texts)
        self._metadatas.extend(new_metadatas)
        self._chunk_indices.extend(new_chunk_indices)

        self._rebuild_index()
        logger.info("BM25 索引追加 %d 个文档块，当前总量: %d", len(texts), len(self._documents))

    def remove_by_ids(self, doc_ids: list[int]) -> int:
        """
        按序号移除文档块

        Args:
            doc_ids: 要移除的文档序号列表

        Returns:
            移除的数量
        """
        if not doc_ids:
            return 0

        id_set = set(doc_ids)
        keep_indices = [i for i in range(len(self._documents)) if i not in id_set]

        removed_count = len(self._documents) - len(keep_indices)
        self._documents = [self._documents[i] for i in keep_indices]
        self._metadatas = [self._metadatas[i] for i in keep_indices]
        self._chunk_indices = [self._chunk_indices[i] for i in keep_indices]

        self._rebuild_index()
        logger.info("BM25 索引移除 %d 个文档块，当前总量: %d", removed_count, len(self._documents))
        return removed_count

    def search(self, query: str, top_k: int = 10) -> list[SearchResult]:
        """
        关键词检索

        Args:
            query: 查询文本
            top_k: 返回结果数量

        Returns:
            检索结果列表，按 BM25 分数降序排列
        """
        if self._bm25 is None or not self._documents:
            return []

        # 对查询分词
        query_tokens = self._tokenizer.tokenize(query)
        if not query_tokens:
            return []

        # BM25 检索
        scores = self._bm25.get_scores(query_tokens)

        # 按分数排序取 Top-K
        scored_indices = sorted(
            range(len(scores)), key=lambda i: scores[i], reverse=True
        )[:top_k]

        results = []
        for idx in scored_indices:
            if scores[idx] <= 0:
                continue
            results.append(SearchResult(
                content=self._documents[idx],
                metadata=DocumentMeta(
                    filename=self._metadatas[idx].get("filename", ""),
                    filepath=self._metadatas[idx].get("filepath", ""),
                    suffix=self._metadatas[idx].get("suffix", ""),
                ),
                chunk_index=self._chunk_indices[idx],
                score=float(scores[idx]),
            ))

        return results

    def count(self) -> int:
        """
        返回索引中的文档块数量

        Returns:
            文档块数量
        """
        return len(self._documents)

    def _rebuild_index(self) -> None:
        """重建 BM25 索引"""
        if not self._documents:
            self._bm25 = None
            return

        # 对所有文档分词
        tokenized_docs = [self._tokenizer.tokenize(doc) for doc in self._documents]
        self._bm25 = BM25Okapi(tokenized_docs)
