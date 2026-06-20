"""测试 FAISS 向量存储"""

import sys
import os
import shutil
import tempfile

import pytest

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.metadata.extractor import DocumentMeta
from src.vectorstore.base import StoreConfig
from src.vectorstore.faiss_store import FaissVectorStore


# 测试维度
TEST_DIMENSION = 128


@pytest.fixture
def temp_dir() -> str:
    """创建临时目录"""
    dir_path = tempfile.mkdtemp()
    yield dir_path
    shutil.rmtree(dir_path, ignore_errors=True)


@pytest.fixture
def faiss_config(temp_dir: str) -> StoreConfig:
    """创建 FAISS 存储配置"""
    return StoreConfig(
        persist_dir=os.path.join(temp_dir, "faiss"),
        collection_name="test_faiss"
    )


@pytest.fixture
def faiss_store(faiss_config: StoreConfig) -> FaissVectorStore:
    """创建 FAISS 向量存储实例"""
    return FaissVectorStore(faiss_config, dimension=TEST_DIMENSION)


def create_test_data(
    num_items: int, dimension: int, filepath: str = "/test/doc.txt"
) -> tuple[list[str], list[list[float]], list[DocumentMeta], list[int]]:
    """创建测试数据"""
    texts = [f"测试文本内容 {i}" for i in range(num_items)]
    # 创建归一化的随机向量
    import numpy as np
    embeddings_raw = np.random.randn(num_items, dimension).astype(np.float32)
    embeddings_raw = embeddings_raw / np.linalg.norm(embeddings_raw, axis=1, keepdims=True)
    embeddings = embeddings_raw.tolist()
    metadatas = [
        DocumentMeta(
            filename=os.path.basename(filepath),
            filepath=filepath,
            suffix=os.path.splitext(filepath)[1]
        )
        for _ in range(num_items)
    ]
    chunk_indices = list(range(num_items))
    return texts, embeddings, metadatas, chunk_indices


class TestFaissVectorStore:
    """测试 FAISS 向量存储"""

    def test_add_and_count(self, faiss_store: FaissVectorStore):
        """测试添加数据和计数"""
        texts, embeddings, metadatas, chunk_indices = create_test_data(5, TEST_DIMENSION)
        faiss_store.add(texts, embeddings, metadatas, chunk_indices)
        assert faiss_store.count() == 5

    def test_add_empty_list(self, faiss_store: FaissVectorStore):
        """测试添加空列表"""
        faiss_store.add([], [], [], [])
        assert faiss_store.count() == 0

    def test_search_returns_results(self, faiss_store: FaissVectorStore):
        """测试搜索返回结果"""
        texts, embeddings, metadatas, chunk_indices = create_test_data(5, TEST_DIMENSION)
        faiss_store.add(texts, embeddings, metadatas, chunk_indices)
        # 用第一个向量搜索
        results = faiss_store.search(embeddings[0], top_k=3)
        assert len(results) > 0
        assert len(results) <= 3

    def test_search_result_structure(self, faiss_store: FaissVectorStore):
        """测试搜索结果结构"""
        texts, embeddings, metadatas, chunk_indices = create_test_data(3, TEST_DIMENSION)
        faiss_store.add(texts, embeddings, metadatas, chunk_indices)
        results = faiss_store.search(embeddings[0], top_k=2)
        assert len(results) > 0
        result = results[0]
        assert hasattr(result, "content")
        assert hasattr(result, "metadata")
        assert hasattr(result, "chunk_index")
        assert hasattr(result, "score")
        assert isinstance(result.score, float)

    def test_search_empty_store(self, faiss_store: FaissVectorStore):
        """测试空库搜索"""
        import numpy as np
        query = np.random.randn(TEST_DIMENSION).astype(np.float32).tolist()
        results = faiss_store.search(query, top_k=5)
        assert results == []

    def test_delete_by_source(self, faiss_store: FaissVectorStore):
        """测试按来源删除"""
        texts, embeddings, metadatas, chunk_indices = create_test_data(3, TEST_DIMENSION, "/doc1.txt")
        faiss_store.add(texts, embeddings, metadatas, chunk_indices)
        texts2, embeddings2, metadatas2, chunk_indices2 = create_test_data(2, TEST_DIMENSION, "/doc2.txt")
        faiss_store.add(texts2, embeddings2, metadatas2, chunk_indices2)
        assert faiss_store.count() == 5
        deleted = faiss_store.delete_by_source("/doc1.txt")
        assert deleted == 3
        assert faiss_store.count() == 2

    def test_delete_nonexistent_source(self, faiss_store: FaissVectorStore):
        """测试删除不存在的来源"""
        deleted = faiss_store.delete_by_source("/nonexistent.txt")
        assert deleted == 0

    def test_list_sources(self, faiss_store: FaissVectorStore):
        """测试列出来源"""
        texts, embeddings, metadatas, chunk_indices = create_test_data(3, TEST_DIMENSION, "/doc1.txt")
        faiss_store.add(texts, embeddings, metadatas, chunk_indices)
        texts2, embeddings2, metadatas2, chunk_indices2 = create_test_data(2, TEST_DIMENSION, "/doc2.txt")
        faiss_store.add(texts2, embeddings2, metadatas2, chunk_indices2)
        sources = faiss_store.list_sources()
        assert len(sources) == 2
        assert "/doc1.txt" in sources
        assert "/doc2.txt" in sources

    def test_list_sources_empty(self, faiss_store: FaissVectorStore):
        """测试空库列出来源"""
        sources = faiss_store.list_sources()
        assert sources == []

    def test_persistence(self, faiss_config: StoreConfig):
        """测试持久化"""
        # 写入数据
        store1 = FaissVectorStore(faiss_config, dimension=TEST_DIMENSION)
        texts, embeddings, metadatas, chunk_indices = create_test_data(3, TEST_DIMENSION)
        store1.add(texts, embeddings, metadatas, chunk_indices)
        # 重新加载
        store2 = FaissVectorStore(faiss_config, dimension=TEST_DIMENSION)
        assert store2.count() == 3

    def test_search_with_filter(self, faiss_store: FaissVectorStore):
        """测试带过滤条件的搜索"""
        texts, embeddings, metadatas, chunk_indices = create_test_data(3, TEST_DIMENSION, "/doc1.txt")
        faiss_store.add(texts, embeddings, metadatas, chunk_indices)
        texts2, embeddings2, metadatas2, chunk_indices2 = create_test_data(3, TEST_DIMENSION, "/doc2.txt")
        faiss_store.add(texts2, embeddings2, metadatas2, chunk_indices2)
        # 搜索并过滤
        import numpy as np
        query = np.random.randn(TEST_DIMENSION).astype(np.float32).tolist()
        results = faiss_store.search(query, top_k=10, filter_metadata={"filepath": "/doc1.txt"})
        for result in results:
            assert result.metadata.filepath == "/doc1.txt"


class TestVectorStorePersistence:
    """向量存储持久化测试"""

    def test_faiss_persistence(self, temp_dir: str):
        """测试 FAISS 持久化"""
        config = StoreConfig(
            persist_dir=os.path.join(temp_dir, "faiss_persist"),
            collection_name="test"
        )
        store1 = FaissVectorStore(config, dimension=TEST_DIMENSION)
        texts, embeddings, metadatas, chunk_indices = create_test_data(3, TEST_DIMENSION)
        store1.add(texts, embeddings, metadatas, chunk_indices)
        # 重新加载
        store2 = FaissVectorStore(config, dimension=TEST_DIMENSION)
        assert store2.count() == 3
        sources = store2.list_sources()
        assert len(sources) == 1
