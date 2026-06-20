"""解析器模块"""

from src.parsers.base import BaseParser, ParseResult
from src.parsers.docx import DocxParser
from src.parsers.md import MarkdownParser
from src.parsers.pdf import PdfParser


class ParserFactory:
    """解析器工厂，根据文件后缀选择合适的解析器"""

    # 解析器注册表
    _parsers: dict[str, type[BaseParser]] = {
        ".docx": DocxParser,
        ".pdf": PdfParser,
        ".md": MarkdownParser,
    }

    @classmethod
    def get_parser(cls, suffix: str) -> BaseParser:
        """
        根据文件后缀获取解析器实例

        Args:
            suffix: 文件后缀，如 ".docx"

        Returns:
            对应的解析器实例

        Raises:
            ValueError: 不支持的文件后缀
        """
        suffix = suffix.lower()
        if suffix not in cls._parsers:
            raise ValueError(f"不支持的文件后缀: {suffix}，支持的后缀: {cls.supported_suffixes()}")
        return cls._parsers[suffix]()

    @classmethod
    def supported_suffixes(cls) -> list[str]:
        """
        返回所有支持的文件后缀

        Returns:
            支持的后缀列表
        """
        return list(cls._parsers.keys())
