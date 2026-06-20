"""解析器基类"""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from src.metadata.extractor import DocumentMeta


@dataclass
class ParseResult:
    """解析结果"""
    text: str               # 完整文本内容
    metadata: DocumentMeta  # 文档元数据


class BaseParser(ABC):
    """解析器抽象基类"""

    @abstractmethod
    def parse(self, filepath: str) -> ParseResult:
        """
        解析文档，提取文本内容

        Args:
            filepath: 文件路径

        Returns:
            ParseResult 对象
        """
        pass

    @abstractmethod
    def supported_suffix(self) -> list[str]:
        """
        返回支持的文件后缀列表

        Returns:
            支持的后缀列表，如 [".docx"]
        """
        pass
