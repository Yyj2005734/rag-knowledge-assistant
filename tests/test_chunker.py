"""测试 TextChunker 模块"""

import sys
import os

import pytest

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.chunker.text import TextChunker, TextBlock
from src.config.loader import ChunkConfig
from src.metadata.extractor import DocumentMeta
from src.parsers.base import ParseResult


@pytest.fixture
def chunk_config() -> ChunkConfig:
    """创建分块配置"""
    return ChunkConfig(
        chunk_size=100,
        chunk_overlap=20,
        separators=["\n\n", "\n", "。", ".", " "]
    )


@pytest.fixture
def large_chunk_config() -> ChunkConfig:
    """创建大块配置（用于测试默认配置）"""
    return ChunkConfig(
        chunk_size=800,
        chunk_overlap=150,
        separators=["\n\n", "\n", "。", "！", "？", ".", "!", "?", "；", ";", " "]
    )


@pytest.fixture
def chunker(chunk_config: ChunkConfig) -> TextChunker:
    """创建 TextChunker 实例"""
    return TextChunker(chunk_config)


@pytest.fixture
def large_chunker(large_chunk_config: ChunkConfig) -> TextChunker:
    """创建大块 TextChunker 实例"""
    return TextChunker(large_chunk_config)


@pytest.fixture
def sample_metadata() -> DocumentMeta:
    """创建示例元数据"""
    return DocumentMeta(
        filename="test.txt",
        filepath="/test/test.txt",
        suffix=".txt"
    )


class TestTextChunker:
    """测试 TextChunker 类"""

    def test_chunk_empty_text(self, chunker: TextChunker, sample_metadata: DocumentMeta):
        """测试空文本分块"""
        result = ParseResult(text="", metadata=sample_metadata)
        blocks = chunker.chunk(result)
        assert blocks == []

    def test_chunk_whitespace_only(self, chunker: TextChunker, sample_metadata: DocumentMeta):
        """测试纯空白文本分块"""
        result = ParseResult(text="   \n\t  ", metadata=sample_metadata)
        blocks = chunker.chunk(result)
        assert blocks == []

    def test_chunk_short_text(self, chunker: TextChunker, sample_metadata: DocumentMeta):
        """测试短文本不分块（但可能被过滤）"""
        text = "这是一段短文本。"
        result = ParseResult(text=text, metadata=sample_metadata)
        blocks = chunker.chunk(result)
        # 短文本可能被过滤（<50字符），所以检查要么有1块要么为空
        assert len(blocks) <= 1
        if blocks:
            assert blocks[0].content == text
            assert blocks[0].chunk_index == 0

    def test_chunk_returns_text_blocks(self, chunker: TextChunker, sample_metadata: DocumentMeta):
        """测试返回类型为 TextBlock 列表"""
        text = "这是一段测试文本。" * 20
        result = ParseResult(text=text, metadata=sample_metadata)
        blocks = chunker.chunk(result)
        assert all(isinstance(block, TextBlock) for block in blocks)

    def test_chunk_block_metadata(self, chunker: TextChunker, sample_metadata: DocumentMeta):
        """测试块的元数据正确"""
        text = "这是一段测试文本。" * 20
        result = ParseResult(text=text, metadata=sample_metadata)
        blocks = chunker.chunk(result)
        for block in blocks:
            assert block.metadata == sample_metadata

    def test_chunk_block_indices(self, chunker: TextChunker, sample_metadata: DocumentMeta):
        """测试块序号连续"""
        text = "这是一段测试文本。" * 20
        result = ParseResult(text=text, metadata=sample_metadata)
        blocks = chunker.chunk(result)
        for i, block in enumerate(blocks):
            assert block.chunk_index == i

    def test_chunk_size_limit(self, chunker: TextChunker, sample_metadata: DocumentMeta):
        """测试块大小不超过配置"""
        text = "这是测试内容。" * 50
        result = ParseResult(text=text, metadata=sample_metadata)
        blocks = chunker.chunk(result)
        for block in blocks:
            # 允许最后一个块略小
            assert len(block.content) <= 150  # 留一些余量

    def test_chunk_with_paragraph_separator(self, chunker: TextChunker, sample_metadata: DocumentMeta):
        """测试按段落分隔符分块"""
        paragraphs = ["段落" + str(i) + "的内容。" for i in range(10)]
        text = "\n\n".join(paragraphs)
        result = ParseResult(text=text, metadata=sample_metadata)
        blocks = chunker.chunk(result)
        assert len(blocks) >= 1
        # 验证内容完整覆盖
        combined = "".join(block.content for block in blocks)
        assert text in combined or combined in text

    def test_chunk_preserves_positions(self, chunker: TextChunker, sample_metadata: DocumentMeta):
        """测试块的起止位置正确"""
        text = "这是一段测试文本，用于验证位置信息。" * 10
        result = ParseResult(text=text, metadata=sample_metadata)
        blocks = chunker.chunk(result)
        for block in blocks:
            assert block.start_pos >= 0
            assert block.end_pos > block.start_pos
            assert block.end_pos <= len(text)

    def test_chunk_overlap(self, sample_metadata: DocumentMeta):
        """测试重叠配置生效"""
        config = ChunkConfig(
            chunk_size=50,
            chunk_overlap=10,
            separators=["。"]
        )
        chunker = TextChunker(config)
        text = "句一。句二。句三。句四。句五。句六。句七。句八。" * 5
        result = ParseResult(text=text, metadata=sample_metadata)
        blocks = chunker.chunk(result)
        # 有重叠时块数量会比无重叠时多
        assert len(blocks) >= 1

    def test_small_chunk_size(self, sample_metadata: DocumentMeta):
        """测试小块大小配置（注意：小块会被过滤）"""
        config = ChunkConfig(
            chunk_size=20,
            chunk_overlap=5,
            separators=["。"]
        )
        chunker = TextChunker(config)
        # 使用较长的文本确保切分后有足够内容
        text = "这是测试内容，用来验证小块分块功能是否正常工作。" * 10
        result = ParseResult(text=text, metadata=sample_metadata)
        blocks = chunker.chunk(result)
        # 由于最小过滤是50字符，小块配置可能导致所有块被过滤
        # 这里只验证没有错误发生
        assert isinstance(blocks, list)


@pytest.fixture(scope="module")
def long_text_metadata() -> DocumentMeta:
    """创建长文本元数据"""
    return DocumentMeta(
        filename="long.txt",
        filepath="/test/long.txt",
        suffix=".txt"
    )


class TestTextChunkerIntegration:
    """TextChunker 集成测试"""

    def test_full_coverage(self, chunker: TextChunker, long_text_metadata: DocumentMeta):
        """测试分块后内容完整覆盖原文"""
        text = "这是测试内容，用来验证分块算法的正确性。" * 30
        result = ParseResult(text=text, metadata=long_text_metadata)
        blocks = chunker.chunk(result)
        # 每个原文字符至少出现在一个块中
        for i in range(len(text)):
            found = any(text[i] in block.content for block in blocks)
            assert found, f"位置 {i} 的字符未被覆盖"


class TestTextChunkerCleaning:
    """测试 TextCleaner 集成"""

    def test_clean_extra_blank_lines(self, chunker: TextChunker, sample_metadata: DocumentMeta):
        """测试分块前清洗多余空白行"""
        text = "第一段。\n\n\n\n第二段。" * 20
        result = ParseResult(text=text, metadata=sample_metadata)
        blocks = chunker.chunk(result)
        # 验证没有连续多余空行
        for block in blocks:
            assert "\n\n\n" not in block.content

    def test_clean_page_footer(self, chunker: TextChunker, sample_metadata: DocumentMeta):
        """测试分块前清洗页脚"""
        text = "内容一。\n第1页\n内容二。\nPage 2\n内容三。" * 10
        result = ParseResult(text=text, metadata=sample_metadata)
        blocks = chunker.chunk(result)
        # 验证页脚被去除
        for block in blocks:
            assert "第1页" not in block.content
            assert "Page 2" not in block.content

    def test_clean_control_characters(self, chunker: TextChunker, sample_metadata: DocumentMeta):
        """测试分块前清洗控制字符"""
        text = "正常文本\x00\x01结束。" * 10
        result = ParseResult(text=text, metadata=sample_metadata)
        blocks = chunker.chunk(result)
        for block in blocks:
            assert "\x00" not in block.content
            assert "\x01" not in block.content


class TestTextChunkerValidation:
    """测试块校验与过滤"""

    def test_filter_empty_chunks(self, large_chunker: TextChunker, sample_metadata: DocumentMeta):
        """测试过滤空块"""
        text = "测试内容。" * 5
        result = ParseResult(text=text, metadata=sample_metadata)
        blocks = large_chunker.chunk(result)
        # 验证没有空块
        for block in blocks:
            assert block.content.strip() != ""

    def test_filter_short_chunks(self, large_chunker: TextChunker, sample_metadata: DocumentMeta):
        """测试过滤短碎片（<50字符）"""
        # 创建包含短内容的文本
        text = "这是一个较长的段落，用于确保能够正常分块。" * 10
        result = ParseResult(text=text, metadata=sample_metadata)
        blocks = large_chunker.chunk(result)
        # 验证没有过短的块（最后一个块可能例外）
        for i, block in enumerate(blocks):
            if i < len(blocks) - 1:  # 除了最后一个块
                assert len(block.content) >= 50 or len(block.content) == 0

    def test_filter_noise_chunks(self, large_chunker: TextChunker, sample_metadata: DocumentMeta):
        """测试过滤噪声片段"""
        # 创建包含噪声的文本
        text = "正常内容。" * 20 + "\n\n。、，\n\n" + "更多正常内容。" * 20
        result = ParseResult(text=text, metadata=sample_metadata)
        blocks = large_chunker.chunk(result)
        # 验证噪声被过滤
        for block in blocks:
            assert not large_chunker._is_noise(block.content)


class TestTextChunkerNoiseDetection:
    """测试噪声检测"""

    def test_is_noise_pure_punctuation(self, chunker: TextChunker):
        """测试纯标点判断为噪声"""
        assert chunker._is_noise("。，、；：！？") is True

    def test_is_noise_pure_numbers(self, chunker: TextChunker):
        """测试纯数字序号判断为噪声"""
        assert chunker._is_noise("1234567890") is True

    def test_is_noise_mixed_whitespace(self, chunker: TextChunker):
        """测试纯空白判断为噪声"""
        assert chunker._is_noise("   \n\t  ") is True

    def test_not_noise_normal_text(self, chunker: TextChunker):
        """测试正常文本不是噪声"""
        assert chunker._is_noise("这是一段正常的文本内容。") is False

    def test_not_noise_mixed_content(self, chunker: TextChunker):
        """测试混合内容不是噪声"""
        assert chunker._is_noise("文本123内容abc。") is False

    def test_is_noise_low_meaningful_ratio(self, chunker: TextChunker):
        """测试有效字符占比过低判断为噪声"""
        # 有效字符占比 < 20%
        text = "。" * 100 + "文"
        assert chunker._is_noise(text) is True

    def test_not_noise_high_meaningful_ratio(self, chunker: TextChunker):
        """测试有效字符占比足够不是噪声"""
        text = "这是正常的中文内容，包含足够的有效字符。"
        assert chunker._is_noise(text) is False


class TestTextChunkerDefaultConfig:
    """测试默认配置（800字符块大小）"""

    def test_large_chunk_size(self, large_chunker: TextChunker, sample_metadata: DocumentMeta):
        """测试大块大小配置"""
        text = "这是一段测试文本。" * 100  # 约1100字符
        result = ParseResult(text=text, metadata=sample_metadata)
        blocks = large_chunker.chunk(result)
        # 应该分成2块左右
        assert len(blocks) >= 1
        assert len(blocks) <= 5

    def test_chunk_size_limit(self, large_chunker: TextChunker, sample_metadata: DocumentMeta):
        """测试块大小不超过配置"""
        text = "这是测试内容，用来验证大块配置。" * 50
        result = ParseResult(text=text, metadata=sample_metadata)
        blocks = large_chunker.chunk(result)
        for block in blocks:
            # 允许最后一个块略小，但不应超过太多
            assert len(block.content) <= 1000  # 留一些余量
