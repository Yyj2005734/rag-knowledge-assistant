"""测试 LocalEmbedding 模块"""

import sys
import os

import pytest

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.embedding.base import EmbeddingConfig
from src.embedding.local import LocalEmbedding


# 测试配置
MODEL_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "models",
    "bge-small-zh-v1.5"
)


@pytest.fixture(scope="module")
def embedding_config() -> EmbeddingConfig:
    """创建 Embedding 配置"""
    return EmbeddingConfig(
        provider="local",
        model_path=MODEL_PATH,
        batch_size=8,
        device="cpu"
    )


@pytest.fixture(scope="module")
def local_embedding(embedding_config: EmbeddingConfig) -> LocalEmbedding:
    """创建 LocalEmbedding 实例"""
    return LocalEmbedding(embedding_config)


class TestLocalEmbedding:
    """测试 LocalEmbedding 类"""

    def test_embed_returns_list_float(self, local_embedding: LocalEmbedding):
        """测试 embed 返回类型为 list[float]"""
        result = local_embedding.embed("测试文本")
        assert isinstance(result, list)
        assert all(isinstance(x, float) for x in result)

    def test_embed_dimension(self, local_embedding: LocalEmbedding):
        """测试 embed 返回向量维度正确"""
        result = local_embedding.embed("测试文本")
        expected_dim = local_embedding.dimension()
        assert len(result) == expected_dim

    def test_embed_normalized(self, local_embedding: LocalEmbedding):
        """测试 embed 返回归一化向量"""
        result = local_embedding.embed("测试文本")
        # 计算向量的 L2 范数
        norm = sum(x ** 2 for x in result) ** 0.5
        # 归一化向量的范数应该接近 1
        assert abs(norm - 1.0) < 0.01

    def test_embed_batch_returns_list_of_list(self, local_embedding: LocalEmbedding):
        """测试 embed_batch 返回类型为 list[list[float]]"""
        texts = ["文本一", "文本二", "文本三"]
        results = local_embedding.embed_batch(texts)
        assert isinstance(results, list)
        assert len(results) == 3
        assert all(isinstance(vec, list) for vec in results)
        assert all(isinstance(x, float) for vec in results for x in vec)

    def test_embed_batch_dimensions(self, local_embedding: LocalEmbedding):
        """测试 embed_batch 返回向量维度一致"""
        texts = ["文本一", "文本二", "文本三"]
        results = local_embedding.embed_batch(texts)
        expected_dim = local_embedding.dimension()
        for vec in results:
            assert len(vec) == expected_dim

    def test_embed_batch_empty_list(self, local_embedding: LocalEmbedding):
        """测试 embed_batch 空列表输入"""
        results = local_embedding.embed_batch([])
        assert results == []

    def test_dimension_returns_int(self, local_embedding: LocalEmbedding):
        """测试 dimension 返回 int 类型"""
        dim = local_embedding.dimension()
        assert isinstance(dim, int)
        assert dim > 0

    def test_model_path_not_exists(self):
        """测试模型路径不存在时抛出异常"""
        config = EmbeddingConfig(
            provider="local",
            model_path="/nonexistent/path",
            device="cpu"
        )
        embedding = LocalEmbedding(config)
        with pytest.raises(FileNotFoundError):
            embedding.embed("测试")
