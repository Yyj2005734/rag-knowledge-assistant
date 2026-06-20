"""测试完整 RAG 流程"""

import sys
import os
import shutil
import tempfile

import pytest

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config.loader import ChunkConfig, EmbeddingConfig, StoreConfig
from src.chunker.text import TextChunker
from src.embedding.local import LocalEmbedding
from src.parsers.docx import DocxParser
from src.vectorstore.faiss_store import FaissVectorStore


# 路径配置
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(PROJECT_ROOT, "models", "bge-small-zh-v1.5")
TEST_DOCX = os.path.join(PROJECT_ROOT, "docx", "rag_test_questions.docx")


@pytest.fixture(scope="module")
def temp_dir() -> str:
    """创建临时目录"""
    dir_path = tempfile.mkdtemp()
    yield dir_path
    shutil.rmtree(dir_path, ignore_errors=True)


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
def chunk_config() -> ChunkConfig:
    """创建分块配置"""
    return ChunkConfig(
        chunk_size=500,
        chunk_overlap=100,
        separators=["\n\n", "\n", "。", ".", " "]
    )


@pytest.fixture(scope="module")
def embedding(embedding_config: EmbeddingConfig) -> LocalEmbedding:
    """创建 Embedding 实例"""
    return LocalEmbedding(embedding_config)


@pytest.fixture(scope="module")
def chunker(chunk_config: ChunkConfig) -> TextChunker:
    """创建 TextChunker 实例"""
    return TextChunker(chunk_config)


@pytest.fixture(scope="module")
def vector_store(temp_dir: str, embedding: LocalEmbedding) -> FaissVectorStore:
    """创建向量存储实例"""
    config = StoreConfig(
        persist_dir=os.path.join(temp_dir, "vectorstore"),
        collection_name="test_pipeline"
    )
    return FaissVectorStore(config, dimension=embedding.dimension())


class TestDocxParser:
    """测试 DOCX 解析器"""

    def test_parse_returns_parse_result(self):
        """测试解析返回 ParseResult"""
        parser = DocxParser()
        result = parser.parse(TEST_DOCX)
        assert hasattr(result, "text")
        assert hasattr(result, "metadata")

    def test_parse_text_not_empty(self):
        """测试解析文本非空"""
        parser = DocxParser()
        result = parser.parse(TEST_DOCX)
        assert len(result.text) > 0

    def test_parse_metadata(self):
        """测试元数据正确"""
        parser = DocxParser()
        result = parser.parse(TEST_DOCX)
        assert result.metadata.filename == "rag_test_questions.docx"
        assert result.metadata.suffix == ".docx"

    def test_supported_suffix(self):
        """测试支持的后缀"""
        parser = DocxParser()
        assert ".docx" in parser.supported_suffix()


class TestChunking:
    """测试分块流程"""

    def test_chunk_docx(self, chunker: TextChunker):
        """测试 DOCX 文档分块"""
        parser = DocxParser()
        result = parser.parse(TEST_DOCX)
        blocks = chunker.chunk(result)
        assert len(blocks) >= 1

    def test_chunk_content_not_empty(self, chunker: TextChunker):
        """测试分块内容非空"""
        parser = DocxParser()
        result = parser.parse(TEST_DOCX)
        blocks = chunker.chunk(result)
        for block in blocks:
            assert len(block.content.strip()) > 0

    def test_chunk_metadata_preserved(self, chunker: TextChunker):
        """测试分块元数据保留"""
        parser = DocxParser()
        result = parser.parse(TEST_DOCX)
        blocks = chunker.chunk(result)
        for block in blocks:
            assert block.metadata.filename == "rag_test_questions.docx"

    def test_chunk_indices_sequential(self, chunker: TextChunker):
        """测试分块序号连续"""
        parser = DocxParser()
        result = parser.parse(TEST_DOCX)
        blocks = chunker.chunk(result)
        for i, block in enumerate(blocks):
            assert block.chunk_index == i


class TestEmbedding:
    """测试向量化流程"""

    def test_embed_single_text(self, embedding: LocalEmbedding):
        """测试单条文本向量化"""
        vector = embedding.embed("测试文本")
        assert isinstance(vector, list)
        assert len(vector) == embedding.dimension()

    def test_embed_batch_texts(self, embedding: LocalEmbedding):
        """测试批量文本向量化"""
        texts = ["文本一", "文本二", "文本三"]
        vectors = embedding.embed_batch(texts)
        assert len(vectors) == 3
        for vec in vectors:
            assert len(vec) == embedding.dimension()


class TestVectorStore:
    """测试向量存储"""

    def test_add_and_search(
        self,
        vector_store: FaissVectorStore,
        embedding: LocalEmbedding
    ):
        """测试添加和搜索"""
        # 准备测试数据
        texts = ["这是一段测试文本", "另一段测试内容"]
        embeddings = embedding.embed_batch(texts)
        from src.metadata.extractor import DocumentMeta
        metadatas = [
            DocumentMeta(filename="test.txt", filepath="/test.txt", suffix=".txt"),
            DocumentMeta(filename="test.txt", filepath="/test.txt", suffix=".txt"),
        ]
        chunk_indices = [0, 1]

        # 添加
        vector_store.add(texts, embeddings, metadatas, chunk_indices)
        assert vector_store.count() == 2

        # 搜索
        query_vec = embedding.embed("测试")
        results = vector_store.search(query_vec, top_k=2)
        assert len(results) > 0

    def test_delete_and_list(self, temp_dir: str, embedding: LocalEmbedding):
        """测试删除和列表"""
        from src.metadata.extractor import DocumentMeta
        # 使用独立的存储避免干扰
        config = StoreConfig(
            persist_dir=os.path.join(temp_dir, "delete_list_test"),
            collection_name="test"
        )
        store = FaissVectorStore(config, dimension=embedding.dimension())

        texts = ["测试文本"]
        embeddings = embedding.embed_batch(texts)
        metadatas = [DocumentMeta(filename="del.txt", filepath="/del.txt", suffix=".txt")]
        chunk_indices = [0]

        store.add(texts, embeddings, metadatas, chunk_indices)
        sources = store.list_sources()
        assert "/del.txt" in sources

        deleted = store.delete_by_source("/del.txt")
        assert deleted == 1
        assert store.count() == 0


class TestFullPipeline:
    """测试完整流程"""

    def test_ingest_and_query(self, temp_dir: str, embedding: LocalEmbedding):
        """测试完整入库和查询流程"""
        # 创建存储
        config = StoreConfig(
            persist_dir=os.path.join(temp_dir, "pipeline_test"),
            collection_name="test"
        )
        store = FaissVectorStore(config, dimension=embedding.dimension())
        chunker_config = ChunkConfig(chunk_size=500, chunk_overlap=100)
        chunker = TextChunker(chunker_config)

        # 1. 解析文档
        parser = DocxParser()
        parse_result = parser.parse(TEST_DOCX)
        assert len(parse_result.text) > 0

        # 2. 分块
        blocks = chunker.chunk(parse_result)
        assert len(blocks) >= 1

        # 3. 向量化
        texts = [block.content for block in blocks]
        embeddings = embedding.embed_batch(texts)
        assert len(embeddings) == len(blocks)

        # 4. 入库
        metadatas = [block.metadata for block in blocks]
        chunk_indices = [block.chunk_index for block in blocks]
        store.add(texts, embeddings, metadatas, chunk_indices)
        assert store.count() == len(blocks)

        # 5. 检索
        query = "什么是 RAG？"
        query_embedding = embedding.embed(query)
        results = store.search(query_embedding, top_k=3)
        assert len(results) > 0

        # 验证检索结果
        for result in results:
            assert len(result.content) > 0
            assert result.score > 0

    def test_multiple_files_pipeline(self, temp_dir: str, embedding: LocalEmbedding):
        """测试多文件入库流程"""
        config = StoreConfig(
            persist_dir=os.path.join(temp_dir, "multi_test"),
            collection_name="test"
        )
        store = FaissVectorStore(config, dimension=embedding.dimension())
        chunker_config = ChunkConfig(chunk_size=500, chunk_overlap=100)
        chunker = TextChunker(chunker_config)
        parser = DocxParser()

        # 入库多个文档
        docx_dir = os.path.join(PROJECT_ROOT, "docx")
        docx_files = [f for f in os.listdir(docx_dir) if f.endswith(".docx")]

        for docx_file in docx_files:
            filepath = os.path.join(docx_dir, docx_file)
            parse_result = parser.parse(filepath)
            blocks = chunker.chunk(parse_result)
            texts = [block.content for block in blocks]
            embeddings = embedding.embed_batch(texts)
            metadatas = [block.metadata for block in blocks]
            chunk_indices = [block.chunk_index for block in blocks]
            store.add(texts, embeddings, metadatas, chunk_indices)

        # 验证
        assert store.count() > 0
        sources = store.list_sources()
        assert len(sources) == len(docx_files)

        # 搜索
        query = "测试问题"
        query_embedding = embedding.embed(query)
        results = store.search(query_embedding, top_k=5)
        assert len(results) > 0

    def test_delete_file_pipeline(self, temp_dir: str, embedding: LocalEmbedding):
        """测试删除文件流程"""
        config = StoreConfig(
            persist_dir=os.path.join(temp_dir, "delete_test"),
            collection_name="test"
        )
        store = FaissVectorStore(config, dimension=embedding.dimension())
        chunker_config = ChunkConfig(chunk_size=500, chunk_overlap=100)
        chunker = TextChunker(chunker_config)
        parser = DocxParser()

        # 入库文档
        filepath = TEST_DOCX
        parse_result = parser.parse(filepath)
        blocks = chunker.chunk(parse_result)
        texts = [block.content for block in blocks]
        embeddings = embedding.embed_batch(texts)
        metadatas = [block.metadata for block in blocks]
        chunk_indices = [block.chunk_index for block in blocks]
        store.add(texts, embeddings, metadatas, chunk_indices)

        count_before = store.count()
        assert count_before > 0

        # 删除
        deleted = store.delete_by_source(os.path.abspath(filepath))
        assert deleted == count_before
        assert store.count() == 0
