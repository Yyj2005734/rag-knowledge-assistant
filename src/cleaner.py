"""数据清洗模块"""

import re


class TextCleaner:
    """文本清洗器，在切分前对文本进行预处理"""

    def clean(self, text: str) -> str:
        """
        清洗文本

        Args:
            text: 原始文本

        Returns:
            清洗后的文本
        """
        if not text:
            return text

        # 1. 去除多余空白行（连续 2 个以上换行 → 2 个）
        text = re.sub(r"\n{2,}", "\n\n", text)

        # 2. 去除行首尾空白
        lines = text.split("\n")
        lines = [line.strip() for line in lines]
        text = "\n".join(lines)

        # 2.5 再次压缩空行（strip后可能产生新的连续空行）
        text = re.sub(r"\n{2,}", "\n\n", text)

        # 3. 去除页眉页脚模式（如 "第X页"、"Page X"）
        text = re.sub(r"^第\s*\d+\s*页\s*$", "", text, flags=re.MULTILINE)
        text = re.sub(r"^Page\s+\d+\s*$", "", text, flags=re.MULTILINE | re.IGNORECASE)

        # 3.5 再次压缩空行（去除页眉页脚后可能产生新的连续空行）
        text = re.sub(r"\n{2,}", "\n\n", text)

        # 4. 去除乱码/控制字符（保留中文、英文、数字、常用标点）
        # 保留的字符范围：中文、英文、数字、常用中英文标点、空格、换行
        text = re.sub(
            r"[^一-鿿　-〿＀-￯"
            r"a-zA-Z0-9\s"
            r"。！？；：、，．·…—–\-\"'「」『』（）【】《》,.;:!?\"'()\[\]{}]",
            "",
            text,
        )

        # 5. 去除连续重复空格（保留单个空格）
        text = re.sub(r" {2,}", " ", text)

        # 6. 最终清理：去除首尾空白
        text = text.strip()

        return text
