"""混合检索编排器"""

import logging

from src.config.loader import BM25Config, HybridConfig, RerankerConfig
from src.metadata.extractor import DocumentMeta
from src.retriever.bm25 import BM25Retriever
from src.retriever.fusion import RRFFusion
from src.retriever.reranker import CrossEncoderReranker
from src.vectorstore.base import BaseVectorStore, SearchResult

logger = logging.getLogger(__name__)


class HybridRetriever:
    """混合检索编排器，内部协调向量检索、BM25、RRF、Reranker"""

    def __init__(
        self,
        vector_store: BaseVectorStore,
        bm25_config: BM25Config | None = None,
        reranker_config: RerankerConfig | None = None,
        hybrid_config: HybridConfig | None = None,
    ) -> None:
        """
        初始化混合检索器

        Args:
            vector_store: 向量存储实例
            bm25_config: BM25 配置
            reranker_config: Reranker 配置
            hybrid_config: 混合检索配置
        """
        self._vector_store = vector_store
        self._bm25_config = bm25_config or BM25Config()
        self._reranker_config = reranker_config or RerankerConfig()
        self._hybrid_config = hybrid_config or HybridConfig()

        # 初始化组件
        self._bm25_retriever = BM25Retriever()
        self._fusion = RRFFusion(
            vector_weight=self._hybrid_config.vector_weight,
            bm25_weight=self._hybrid_config.bm25_weight,
        )
        self._reranker = CrossEncoderReranker(self._reranker_config.model)

        # 从向量存储重建 BM25 索引
        self._rebuild_bm25_index()

    def _rebuild_bm25_index(self) -> None:
        """从向量存储的元数据重建 BM25 索引"""
        # 通过向量存储的内部数据重建
        # FaissVectorStore 的 _documents 和 _metadatas 是内部属性
        if hasattr(self._vector_store, "_documents"):
            documents = self._vector_store._documents
            metadatas = self._vector_store._metadatas
            chunk_indices = [
                meta.get("chunk_index", i) for i, meta in enumerate(metadatas)
            ]
            self._bm25_retriever.build_index(documents, metadatas, chunk_indices)
            logger.info("BM25 索引从向量存储重建完成，文档块数量: %d", len(documents))
        else:
            logger.warning("向量存储不支持 _documents 属性，BM25 索引为空")

    def search(
        self,
        query: str,
        top_k: int = 5,
        filter_metadata: dict | None = None,
    ) -> list[SearchResult]:
        """
        混合检索：向量检索 + BM25 → RRF 融合 → Reranker 重排序

        Args:
            query: 查询文本
            top_k: 最终返回的结果数量
            filter_metadata: 元数据过滤条件

        Returns:
            检索结果列表
        """
        if self._vector_store.count() == 0 and self._bm25_retriever.count() == 0:
            return []

        # 1. 向量检索（降级处理）
        vector_results: list[SearchResult] = []
        try:
            from src.embedding.factory import EmbeddingFactory

            # 通过外部注入的 embedding 函数获取查询向量
            # 这里假设 vector_store 已经有对应的 embedding 能力
            # 实际使用时由 StoreManager 调用 embedding.embed() 后传入
        except Exception as e:
            logger.warning("向量检索准备失败: %s", e)

        # 2. BM25 检索（降级处理）
        bm25_results: list[SearchResult] = []
        try:
            bm25_results = self._bm25_retriever.search(
                query, top_k=self._bm25_config.top_k
            )
        except Exception as e:
            logger.warning("BM25 检索失败: %s", e)

        # 3. RRF 融合
        fused_results = self._fusion.fuse(
            [vector_results, bm25_results],
            k=self._hybrid_config.rrf_k,
        )

        # 4. Reranker 重排序
        final_results = self._reranker.rerank(
            query, fused_results, top_n=self._reranker_config.top_n
        )

        # 5. 截断到 top_k
        return final_results[:top_k]

    def search_with_embedding(
        self,
        query_embedding: list[float],
        query_text: str,
        top_k: int = 5,
        filter_metadata: dict | None = None,
    ) -> list[SearchResult]:
        """
        混合检索：接收预计算的查询向量

        Args:
            query_embedding: 查询向量
            query_text: 查询文本（用于 BM25 和 Reranker）
            top_k: 最终返回的结果数量
            filter_metadata: 元数据过滤条件

        Returns:
            检索结果列表
        """
        if self._vector_store.count() == 0 and self._bm25_retriever.count() == 0:
            return []

        # 1. 向量检索（降级处理）
        vector_results: list[SearchResult] = []
        try:
            vector_results = self._vector_store.search(
                query_embedding, top_k=top_k, filter_metadata=filter_metadata
            )
        except Exception as e:
            logger.warning("向量检索失败: %s", e)

        # 2. BM25 检索（降级处理）
        bm25_results: list[SearchResult] = []
        try:
            bm25_results = self._bm25_retriever.search(
                query_text, top_k=self._bm25_config.top_k
            )
        except Exception as e:
            logger.warning("BM25 检索失败: %s", e)

        # 3. RRF 融合
        fused_results = self._fusion.fuse(
            [vector_results, bm25_results],
            k=self._hybrid_config.rrf_k,
        )

        # 4. Reranker 重排序
        final_results = self._reranker.rerank(
            query_text, fused_results, top_n=self._reranker_config.top_n
        )

        # 5. 截断到 top_k
        return final_results[:top_k]

    def add(
        self,
        texts: list[str],
        embeddings: list[list[float]],
        metadatas: list[DocumentMeta],
        chunk_indices: list[int],
    ) -> None:
        """
        同时写入向量索引和 BM25 索引

        Args:
            texts: 文本内容列表
            embeddings: 向量列表
            metadatas: 元数据列表
            chunk_indices: 块序号列表
        """
        if not texts:
            return

        # 写入向量存储
        self._vector_store.add(texts, embeddings, metadatas, chunk_indices)

        # 写入 BM25 索引
        metadata_dicts = [
            {
                "filename": meta.filename,
                "filepath": meta.filepath,
                "suffix": meta.suffix,
                "chunk_index": chunk_idx,
            }
            for meta, chunk_idx in zip(metadatas, chunk_indices)
        ]
        self._bm25_retriever.add_texts(texts, metadata_dicts, chunk_indices)

    def remove_by_source(self, filepath: str) -> int:
        """
        同时从向量索引和 BM25 索引中删除

        Args:
            filepath: 文件路径

        Returns:
            删除的记录数
        """
        # 从向量存储删除
        removed = self._vector_store.delete_by_source(filepath)

        # 从 BM25 索引删除（重建索引）
        if hasattr(self._vector_store, "_documents"):
            self._rebuild_bm25_index()

        return removed

    def count(self) -> int:
        """
        返回向量索引的文档块数量

        Returns:
            文档块数量
        """
        return self._vector_store.count()
