"""FAISS 向量存储实现"""

import json
import os
from pathlib import Path

import faiss
import numpy as np

from src.metadata.extractor import DocumentMeta
from src.vectorstore.base import BaseVectorStore, SearchResult, StoreConfig


class FaissVectorStore(BaseVectorStore):
    """使用 FAISS 实现向量存储"""

    def __init__(self, config: StoreConfig, dimension: int = 512):
        """
        初始化 FAISS 向量存储

        Args:
            config: 存储配置
            dimension: 向量维度
        """
        self.config = config
        self.dimension = dimension

        # 创建持久化目录
        self.persist_dir = os.path.abspath(config.persist_dir)
        os.makedirs(self.persist_dir, exist_ok=True)

        # 索引文件和元数据文件路径
        self.index_path = os.path.join(self.persist_dir, f"{config.collection_name}.index")
        self.metadata_path = os.path.join(self.persist_dir, f"{config.collection_name}_meta.json")

        # 加载或创建索引
        self._index = self._load_index()
        self._documents = []  # 存储文档内容
        self._metadatas = []  # 存储元数据
        self._ids = []        # 存储 ID
        self._load_metadata()

    def _load_index(self) -> faiss.Index:
        """加载 FAISS 索引"""
        if os.path.exists(self.index_path):
            return faiss.read_index(self.index_path)
        else:
            # 创建新索引（使用内积，配合归一化向量实现余弦相似度）
            index = faiss.IndexFlatIP(self.dimension)
            return index

    def _load_metadata(self):
        """加载元数据"""
        if os.path.exists(self.metadata_path):
            with open(self.metadata_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                self._documents = data.get("documents", [])
                self._metadatas = data.get("metadatas", [])
                self._ids = data.get("ids", [])
        else:
            self._documents = []
            self._metadatas = []
            self._ids = []

    def _save_metadata(self):
        """保存元数据"""
        data = {
            "documents": self._documents,
            "metadatas": self._metadatas,
            "ids": self._ids,
        }
        with open(self.metadata_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def _save_index(self):
        """保存 FAISS 索引"""
        faiss.write_index(self._index, self.index_path)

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
        if not texts:
            return

        # 转换为 numpy 数组
        vectors = np.array(embeddings, dtype=np.float32)

        # 添加到索引
        self._index.add(vectors)

        # 存储元数据
        for text, meta, chunk_idx in zip(texts, metadatas, chunk_indices):
            doc_id = f"{meta.filepath}:{chunk_idx}"
            self._ids.append(doc_id)
            self._documents.append(text)
            self._metadatas.append({
                "filename": meta.filename,
                "filepath": meta.filepath,
                "suffix": meta.suffix,
                "chunk_index": chunk_idx,
            })

        # 持久化
        self._save_index()
        self._save_metadata()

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
            filter_metadata: 元数据过滤条件

        Returns:
            检索结果列表，按相似度降序排列
        """
        if self._index.ntotal == 0:
            return []

        # 转换查询向量
        query_vector = np.array([query_embedding], dtype=np.float32)

        # 检索（多取一些以便过滤）
        search_k = min(top_k * 10, self._index.ntotal) if filter_metadata else min(top_k, self._index.ntotal)
        distances, indices = self._index.search(query_vector, search_k)

        # 转换结果
        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx == -1:
                continue

            meta = self._metadatas[idx]

            # 元数据过滤
            if filter_metadata:
                match = True
                for key, value in filter_metadata.items():
                    if meta.get(key) != value:
                        match = False
                        break
                if not match:
                    continue

            results.append(SearchResult(
                content=self._documents[idx],
                metadata=DocumentMeta(
                    filename=meta["filename"],
                    filepath=meta["filepath"],
                    suffix=meta["suffix"]
                ),
                chunk_index=meta["chunk_index"],
                score=float(dist)  # 内积作为相似度分数
            ))

            if len(results) >= top_k:
                break

        return results

    def delete_by_source(self, filepath: str) -> int:
        """
        按文件路径删除文档

        Args:
            filepath: 文件路径

        Returns:
            删除的记录数
        """
        from src.utils.path_utils import normalize_path, paths_match

        # 统一路径
        filepath = normalize_path(filepath)

        # 找到要删除的索引
        indices_to_delete = []
        for i, meta in enumerate(self._metadatas):
            if paths_match(meta.get("filepath", ""), filepath):
                indices_to_delete.append(i)

        if not indices_to_delete:
            return 0

        # 重建索引（FAISS 不支持直接删除）
        keep_indices = [i for i in range(len(self._ids)) if i not in indices_to_delete]

        # 重建索引
        new_index = faiss.IndexFlatIP(self.dimension)
        if keep_indices:
            # 获取保留的向量
            all_vectors = faiss.rev_swig_ptr(self._index.get_xb(), self._index.ntotal * self.dimension)
            all_vectors = all_vectors.reshape(self._index.ntotal, self.dimension)
            keep_vectors = np.array([all_vectors[i] for i in keep_indices], dtype=np.float32)
            new_index.add(keep_vectors)

        self._index = new_index

        # 更新元数据
        self._ids = [self._ids[i] for i in keep_indices]
        self._documents = [self._documents[i] for i in keep_indices]
        self._metadatas = [self._metadatas[i] for i in keep_indices]

        # 持久化
        self._save_index()
        self._save_metadata()

        return len(indices_to_delete)

    def list_sources(self) -> list[str]:
        """
        列出所有已入库的文件路径

        Returns:
            文件路径列表
        """
        sources = set()
        for meta in self._metadatas:
            sources.add(meta.get("filepath"))
        return sorted(list(sources))

    def count(self) -> int:
        """
        返回向量库中的记录总数

        Returns:
            记录总数
        """
        return self._index.ntotal
