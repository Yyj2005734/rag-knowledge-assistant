"""中文分词器"""

import re

import jieba


class JiebaTokenizer:
    """基于 jieba 的中文分词器"""

    # 中英文标点和空白字符
    _PUNCTUATION_PATTERN = re.compile(
        r"[\s　，、。！？；：“”‘’"
        r"\(\)\[\]\{\}<>《》—…·!-/:-@"
        r"[-`{-~]"
    )

    def __init__(self) -> None:
        """初始化分词器，关闭 jieba 的默认日志输出"""
        jieba.setLogLevel(jieba.logging.INFO)

    def tokenize(self, text: str) -> list[str]:
        """
        对文本进行分词，过滤标点和空白

        Args:
            text: 输入文本

        Returns:
            分词后的词项列表
        """
        if not text or not text.strip():
            return []

        # jieba 分词
        tokens = jieba.lcut(text)

        # 过滤标点和空白字符
        filtered = [
            token.strip()
            for token in tokens
            if token.strip() and not self._PUNCTUATION_PATTERN.match(token.strip())
        ]

        return filtered
