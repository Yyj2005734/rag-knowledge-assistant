"""测试 TextCleaner 模块"""

import sys
import os

import pytest

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.cleaner import TextCleaner


@pytest.fixture
def cleaner() -> TextCleaner:
    """创建 TextCleaner 实例"""
    return TextCleaner()


class TestTextCleaner:
    """测试 TextCleaner 类"""

    def test_clean_empty_text(self, cleaner: TextCleaner):
        """测试空文本清洗"""
        assert cleaner.clean("") == ""
        assert cleaner.clean(None) is None

    def test_clean_normal_text(self, cleaner: TextCleaner):
        """测试正常文本保持不变"""
        text = "这是一段正常的文本。"
        assert cleaner.clean(text) == text

    def test_clean_extra_blank_lines(self, cleaner: TextCleaner):
        """测试去除多余空白行"""
        text = "第一行\n\n\n\n第二行"
        result = cleaner.clean(text)
        assert "\n\n\n" not in result
        assert "第一行" in result
        assert "第二行" in result

    def test_clean_line_whitespace(self, cleaner: TextCleaner):
        """测试去除行首尾空白"""
        text = "  第一行  \n  第二行  "
        result = cleaner.clean(text)
        lines = result.split("\n")
        for line in lines:
            assert line == line.strip()

    def test_clean_page_header_footer(self, cleaner: TextCleaner):
        """测试去除页眉页脚"""
        text = "内容一\n第1页\n内容二\nPage 2\n内容三"
        result = cleaner.clean(text)
        assert "第1页" not in result
        assert "Page 2" not in result
        assert "内容一" in result
        assert "内容二" in result
        assert "内容三" in result

    def test_clean_control_characters(self, cleaner: TextCleaner):
        """测试去除控制字符"""
        text = "正常文本\x00\x01\x02结束"
        result = cleaner.clean(text)
        assert "\x00" not in result
        assert "\x01" not in result
        assert "\x02" not in result
        assert "正常文本" in result
        assert "结束" in result

    def test_clean_preserve_chinese(self, cleaner: TextCleaner):
        """测试保留中文字符"""
        text = "中文标点：，。！？；："
        result = cleaner.clean(text)
        for char in "中文标点：，。！？；：":
            assert char in result

    def test_clean_preserve_english(self, cleaner: TextCleaner):
        """测试保留英文字符"""
        text = "English text with numbers 123"
        result = cleaner.clean(text)
        assert "English" in result
        assert "text" in result
        assert "123" in result

    def test_clean_preserve_punctuation(self, cleaner: TextCleaner):
        """测试保留常用标点"""
        text = "测试。！？；：、，（）【】《》"
        result = cleaner.clean(text)
        # 检查标点是否保留
        assert "。" in result
        assert "（" in result
        assert "）" in result

    def test_clean_consecutive_spaces(self, cleaner: TextCleaner):
        """测试去除连续重复空格"""
        text = "这是  测试  文本"
        result = cleaner.clean(text)
        assert "  " not in result
        assert "这是" in result
        assert "测试" in result
        assert "文本" in result

    def test_clean_complex_text(self, cleaner: TextCleaner):
        """测试复杂文本清洗"""
        text = """
这是一个测试文档。


第1页

  第一章 介绍  \

这是正文内容，包含中文和English。

Page 2

  第二章 内容  \
"""
        result = cleaner.clean(text)
        # 验证清洗结果
        assert "\n\n\n" not in result  # 没有多余空行
        assert "第1页" not in result  # 页脚被去除
        assert "Page 2" not in result  # 页脚被去除
        assert "这是一个测试文档" in result  # 内容保留
        assert "第一章" in result
        assert "第二章" in result

    def test_clean_whitespace_only(self, cleaner: TextCleaner):
        """测试纯空白文本"""
        text = "   \n\t\n   "
        result = cleaner.clean(text)
        assert result.strip() == ""


class TestTextCleanerIntegration:
    """TextCleaner 集成测试"""

    def test_clean_before_chunk(self, cleaner: TextCleaner):
        """测试清洗后文本适合切分"""
        text = "段落一。\n\n\n\n段落二。\n\n\n\n段落三。"
        result = cleaner.clean(text)
        # 清洗后应该有清晰的段落分隔
        paragraphs = result.split("\n\n")
        assert len(paragraphs) == 3

    def test_clean_preserves_structure(self, cleaner: TextCleaner):
        """测试清洗保持文档结构"""
        text = "标题\n\n第一段内容。\n\n第二段内容。"
        result = cleaner.clean(text)
        # 保持段落结构
        assert "标题" in result
        assert "第一段内容" in result
        assert "第二段内容" in result
