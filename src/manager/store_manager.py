"""StoreManager 编排器"""

import os
import time
from glob import glob
from typing import Optional

from src.chunker.text import TextChunker
from src.config.loader import (
    ConfigLoader,
    EmbeddingConfig,
    StoreConfig,
)
from src.embedding.factory import EmbeddingFactory
from src.embedding.base import BaseEmbedding
from src.manifest import ManifestEntry, ManifestManager
from src.parsers import ParserFactory
from src.retriever.hybrid import HybridRetriever
from src.vectorstore.base import BaseVectorStore, SearchResult
from src.vectorstore.faiss_store import FaissVectorStore


class StoreManager:
    """StoreManager 编排器，封装完整流程"""

    def __init__(
        self,
        embedding_config: EmbeddingConfig = None,
        store_config: StoreConfig = None,
        config_path: str = None
    ):
        """
        初始化 StoreManager

        Args:
            embedding_config: Embedding 配置，为 None 时从配置文件加载
            store_config: 存储配置，为 None 时从配置文件加载
            config_path: 配置文件路径
        """
        # 加载配置
        config_loader = ConfigLoader(config_path)

        if embedding_config is None:
            embedding_config = config_loader.get_embedding_config()
        if store_config is None:
            store_config = config_loader.get_store_config()

        self._embedding_config = embedding_config
        self._store_config = store_config

        # 初始化组件
        self._embedding = EmbeddingFactory.create(embedding_config)
        self._vector_store = FaissVectorStore(store_config, dimension=self._embedding.dimension())
        self._chunker = TextChunker(config_loader.get_chunk_config())

        # 初始化混合检索器
        self._hybrid_retriever = HybridRetriever(
            vector_store=self._vector_store,
            bm25_config=config_loader.get_bm25_config(),
            reranker_config=config_loader.get_reranker_config(),
            hybrid_config=config_loader.get_hybrid_config(),
        )

    def ingest(self, filepath: str) -> dict:
        """
        入库流程：解析→分块→向量化→入库

        Args:
            filepath: 文件路径

        Returns:
            入库结果统计
        """
        from src.utils.path_utils import normalize_path

        # 统一路径
        filepath = normalize_path(filepath)

        start_time = time.time()

        # 1. 解析文档
        suffix = os.path.splitext(filepath)[1]
        parser = ParserFactory.get_parser(suffix)
        parse_result = parser.parse(filepath)

        # 2. 分块
        text_blocks = self._chunker.chunk(parse_result)

        # 3. 向量化
        texts = [block.content for block in text_blocks]
        embeddings = self._embedding.embed_batch(texts)

        # 4. 入库（同时写入向量索引和 BM25 索引）
        metadatas = [block.metadata for block in text_blocks]
        chunk_indices = [block.chunk_index for block in text_blocks]
        self._hybrid_retriever.add(texts, embeddings, metadatas, chunk_indices)

        elapsed = time.time() - start_time

        return {
            "filepath": filepath,
            "filename": parse_result.metadata.filename,
            "text_length": len(parse_result.text),
            "chunks": len(text_blocks),
            "elapsed": round(elapsed, 2)
        }

    def ingest_text(
        self,
        content: str,
        filename: str,
        source: str = "manual"
    ) -> dict:
        """
        入库纯文本：分块→向量化→入库

        Args:
            content: 纯文本内容
            filename: 文件名
            source: 来源标识

        Returns:
            入库结果统计
        """
        from src.metadata.extractor import DocumentMeta

        start_time = time.time()

        # 创建元数据
        filepath = f"__auto_saved__/{filename}"
        metadata = DocumentMeta(
            filename=filename,
            filepath=filepath,
            suffix=os.path.splitext(filename)[1] or ".txt"
        )

        # 创建 ParseResult 用于分块
        from src.parsers.base import ParseResult

        parse_result = ParseResult(
            text=content,
            metadata=metadata,
        )

        # 1. 分块
        text_blocks = self._chunker.chunk(parse_result)

        # 2. 向量化
        texts = [block.content for block in text_blocks]
        embeddings = self._embedding.embed_batch(texts)

        # 3. 入库
        metadatas = [block.metadata for block in text_blocks]
        chunk_indices = [block.chunk_index for block in text_blocks]
        self._hybrid_retriever.add(texts, embeddings, metadatas, chunk_indices)

        elapsed = time.time() - start_time

        return {
            "filepath": filepath,
            "filename": filename,
            "source": source,
            "text_length": len(content),
            "chunks": len(text_blocks),
            "elapsed": round(elapsed, 2)
        }

    def ingest_directory(
        self,
        dirpath: str,
        pattern: str = "*.docx|*.pdf|*.md",
        manifest: Optional[ManifestManager] = None,
    ) -> dict:
        """
        批量入库

        Args:
            dirpath: 目录路径
            pattern: 文件匹配模式，支持 | 分隔多模式
            manifest: ManifestManager 实例，用于增量判断

        Returns:
            批量入库结果
        """
        # 支持多模式匹配
        patterns = pattern.split("|")
        files = []
        for p in patterns:
            search_pattern = os.path.join(dirpath, "**", p.strip())
            files.extend(glob(search_pattern, recursive=True))

        # 去重
        files = list(set(files))
        files.sort()

        results = []
        total_chunks = 0
        total_elapsed = 0
        success_count = 0
        failed_count = 0
        skipped_count = 0

        for filepath in files:
            try:
                if manifest:
                    result = self.ingest_if_changed(filepath, manifest)
                else:
                    result = self.ingest(filepath)

                results.append(result)

                if result.get("status") == "skipped":
                    skipped_count += 1
                elif "error" in result:
                    failed_count += 1
                else:
                    success_count += 1
                    total_chunks += result.get("chunks", 0)
                    total_elapsed += result.get("elapsed", 0)
            except Exception as e:
                results.append({
                    "filepath": filepath,
                    "error": str(e),
                })
                failed_count += 1

        return {
            "total_files": len(files),
            "success": success_count,
            "failed": failed_count,
            "skipped": skipped_count,
            "total_chunks": total_chunks,
            "total_elapsed": round(total_elapsed, 2),
            "details": results,
        }

    def ingest_if_changed(
        self,
        filepath: str,
        manifest: ManifestManager,
    ) -> dict:
        """
        增量入库：MD5 比对 → 跳过/删除重入

        Args:
            filepath: 文件路径
            manifest: ManifestManager 实例

        Returns:
            入库结果
        """
        from src.utils.path_utils import normalize_path

        # 统一路径
        filepath = normalize_path(filepath)

        start_time = time.time()

        # 计算当前文件 MD5
        current_md5 = manifest.compute_md5(filepath)

        # 获取已有条目
        existing = manifest.get(filepath)

        # MD5 相同则跳过
        if existing and existing.md5 == current_md5:
            return {
                "status": "skipped",
                "filepath": filepath,
                "chunks": existing.chunks,
            }

        # MD5 不同，先删除旧数据
        if existing:
            self.delete_file(filepath)

        # 入库新数据
        result = self.ingest(filepath)

        # 更新 manifest
        entry = ManifestEntry(
            md5=current_md5,
            chunks=result["chunks"],
            ingested_at=time.strftime("%Y-%m-%dT%H:%M:%S"),
        )
        manifest.update(filepath, entry)

        result["status"] = "success"
        return result

    def query(
        self,
        question: str,
        top_k: int = 5,
        filter_metadata: dict = None
    ) -> list[SearchResult]:
        """
        查询流程：查询→向量化→混合检索→重排序

        Args:
            question: 查询文本
            top_k: 返回结果数量
            filter_metadata: 元数据过滤条件

        Returns:
            检索结果列表
        """
        # 1. 向量化查询文本
        query_embedding = self._embedding.embed(question)

        # 2. 混合检索（向量 + BM25 → RRF → Reranker）
        results = self._hybrid_retriever.search_with_embedding(
            query_embedding=query_embedding,
            query_text=question,
            top_k=top_k,
            filter_metadata=filter_metadata,
        )

        return results

    def list_files(self) -> list[str]:
        """
        列出所有已入库的文件路径

        Returns:
            文件路径列表
        """
        return self._vector_store.list_sources()

    def delete_file(self, filepath: str) -> int:
        """
        按文件路径删除文档

        Args:
            filepath: 文件路径

        Returns:
            删除的记录数
        """
        return self._hybrid_retriever.remove_by_source(filepath)

    def stats(self) -> dict:
        """
        获取向量库统计信息

        Returns:
            统计信息
        """
        return {
            "total_chunks": self._hybrid_retriever.count(),
            "total_files": len(self._vector_store.list_sources()),
            "embedding_provider": self._embedding_config.provider,
            "embedding_dimension": self._embedding.dimension(),
            "persist_dir": self._store_config.persist_dir,
            "collection_name": self._store_config.collection_name,
        }
