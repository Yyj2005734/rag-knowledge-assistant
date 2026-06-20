"""元数据提取器"""

import os
from dataclasses import dataclass


@dataclass
class DocumentMeta:
    """文档元数据"""
    filename: str       # 文件名，如 "项目流程.docx"
    filepath: str       # 文件完整路径
    suffix: str         # 文件后缀，如 ".docx"


class MetadataExtractor:
    """元数据提取器，从文件路径提取元数据"""

    @staticmethod
    def extract(filepath: str) -> DocumentMeta:
        """
        从文件路径提取元数据

        Args:
            filepath: 文件完整路径

        Returns:
            DocumentMeta 对象
        """
        # 获取绝对路径
        abs_path = os.path.abspath(filepath)

        # 提取文件名
        filename = os.path.basename(abs_path)

        # 提取文件后缀
        _, suffix = os.path.splitext(filename)

        return DocumentMeta(
            filename=filename,
            filepath=abs_path,
            suffix=suffix.lower()
        )
