"""PDF 解析器"""

from PyPDF2 import PdfReader

from src.metadata.extractor import MetadataExtractor
from src.parsers.base import BaseParser, ParseResult


class PdfParser(BaseParser):
    """PDF 文档解析器"""

    def parse(self, filepath: str) -> ParseResult:
        """
        解析 PDF 文件，提取文本内容

        Args:
            filepath: PDF 文件路径

        Returns:
            ParseResult 对象
        """
        # 提取元数据
        metadata = MetadataExtractor.extract(filepath)

        # 读取 PDF 文件
        reader = PdfReader(filepath)

        # 逐页提取文本
        pages = []
        for page in reader.pages:
            text = page.extract_text()
            if text and text.strip():
                pages.append(text)

        # 拼接为完整文本
        text = "\n".join(pages)

        return ParseResult(text=text, metadata=metadata)

    def supported_suffix(self) -> list[str]:
        """返回支持的文件后缀"""
        return [".pdf"]
