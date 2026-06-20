"""DOCX 解析器"""

from docx import Document

from src.metadata.extractor import MetadataExtractor
from src.parsers.base import BaseParser, ParseResult


class DocxParser(BaseParser):
    """DOCX 文档解析器"""

    def parse(self, filepath: str) -> ParseResult:
        """
        解析 DOCX 文件，提取文本内容

        Args:
            filepath: DOCX 文件路径

        Returns:
            ParseResult 对象
        """
        # 提取元数据
        metadata = MetadataExtractor.extract(filepath)

        # 读取 DOCX 文件
        doc = Document(filepath)

        # 提取段落文本
        paragraphs = []
        for para in doc.paragraphs:
            if para.text.strip():
                paragraphs.append(para.text)

        # 提取表格文本
        for table in doc.tables:
            for row in table.rows:
                row_text = " ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    paragraphs.append(row_text)

        # 拼接为完整文本
        text = "\n".join(paragraphs)

        return ParseResult(text=text, metadata=metadata)

    def supported_suffix(self) -> list[str]:
        """返回支持的文件后缀"""
        return [".docx"]
