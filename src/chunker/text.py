"""文本分块器"""

import re
from dataclasses import dataclass

from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.cleaner import TextCleaner
from src.config.loader import ChunkConfig
from src.metadata.extractor import DocumentMeta
from src.parsers.base import ParseResult


@dataclass
class TextBlock:
    """文本块"""

    content: str  # 文本块内容
    metadata: DocumentMeta  # 关联的文档元数据
    chunk_index: int  # 块序号，从 0 开始
    start_pos: int  # 原文起始位置
    end_pos: int  # 原文结束位置


class TextChunker:
    """文本分块器，将长文本按配置规则切分为结构化块"""

    def __init__(self, config: ChunkConfig):
        """
        初始化文本分块器

        Args:
            config: 分块配置
        """
        self.config = config
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=config.chunk_size,
            chunk_overlap=config.chunk_overlap,
            separators=config.separators,
            length_function=len,
            keep_separator=True,
        )
        self._cleaner = TextCleaner()

    def chunk(self, result: ParseResult) -> list[TextBlock]:
        """
        将文本切分为块

        Args:
            result: 解析结果

        Returns:
            文本块列表
        """
        text = result.text
        if not text.strip():
            return []

        # 1. 清洗文本
        cleaned = self._cleaner.clean(text)

        # 2. 递归切分
        raw_chunks = self._splitter.split_text(cleaned)

        # 3. 校验过滤
        filtered = self._validate_chunks(raw_chunks)

        # 4. 构造 TextBlock 列表
        blocks = []
        current_pos = 0

        for i, chunk_content in enumerate(filtered):
            # 在原文中查找块的位置
            start_pos = text.find(chunk_content, current_pos)
            if start_pos == -1:
                start_pos = current_pos
            end_pos = start_pos + len(chunk_content)

            blocks.append(
                TextBlock(
                    content=chunk_content,
                    metadata=result.metadata,
                    chunk_index=i,
                    start_pos=start_pos,
                    end_pos=end_pos,
                )
            )

            # 更新当前位置
            current_pos = end_pos

        return blocks

    def _validate_chunks(self, chunks: list[str]) -> list[str]:
        """
        后校验与过滤

        Args:
            chunks: 原始切分结果

        Returns:
            过滤后的有效块
        """
        valid = []
        for chunk in chunks:
            chunk = chunk.strip()
            if not chunk:  # 过滤空块
                continue
            if len(chunk) < 50:  # 过滤 <50 字符碎片
                continue
            if self._is_noise(chunk):  # 过滤噪声片段
                continue
            valid.append(chunk)
        return valid

    def _is_noise(self, text: str) -> bool:
        """
        判断是否为噪声片段：纯标点、纯数字序号、无实质内容

        Args:
            text: 待判断文本

        Returns:
            是否为噪声
        """
        # 去掉标点和空白后，有效字符占比
        meaningful = re.sub(r"[\s\W]", "", text)
        if len(meaningful) / max(len(text), 1) < 0.2:  # 有效字符不足 20%
            return True
        # 纯数字（序号）判断为噪声
        if meaningful.isdigit():
            return True
        return False
