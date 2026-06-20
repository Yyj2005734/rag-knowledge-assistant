"""Markdown 解析器"""

from src.metadata.extractor import MetadataExtractor
from src.parsers.base import BaseParser, ParseResult


class MarkdownParser(BaseParser):
    """Markdown 文件解析器"""

    def parse(self, filepath: str) -> ParseResult:
        """
        解析 Markdown 文件，提取文本内容

        Args:
            filepath: 文件路径

        Returns:
            ParseResult 对象
        """
        with open(filepath, "r", encoding="utf-8") as f:
            text = f.read()

        metadata = MetadataExtractor.extract(filepath)

        return ParseResult(text=text, metadata=metadata)

    def supported_suffix(self) -> list[str]:
        """
        返回支持的文件后缀列表

        Returns:
            支持的后缀列表
        """
        return [".md"]
