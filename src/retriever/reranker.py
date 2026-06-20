"""Reranker 重排序"""

import logging
import os

# 强制离线模式，阻止 huggingface_hub 访问网络（必须在 import 前设置）
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

from src.vectorstore.base import SearchResult

logger = logging.getLogger(__name__)


class CrossEncoderReranker:
    """使用交叉编码器对检索结果重排序，支持懒加载"""

    def __init__(self, model_name: str = "BAAI/bge-reranker-base") -> None:
        self._model_name = model_name
        self._model = None

    def _load_model(self) -> None:
        """懒加载交叉编码器模型"""
        if self._model is not None:
            return

        try:
            from sentence_transformers import CrossEncoder

            model_path = self._model_name

            # 相对路径始终转绝对路径
            if not os.path.isabs(model_path):
                project_root = os.path.dirname(
                    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                )
                model_path = os.path.join(project_root, model_path)

            logger.info("加载 Reranker 模型: %s", model_path)
            self._model = CrossEncoder(model_path)
            logger.info("Reranker 模型加载完成")
        except Exception as e:
            logger.error("Reranker 模型加载失败: %s", e)
            raise

    def rerank(
        self,
        query: str,
        results: list[SearchResult],
        top_n: int = 5,
    ) -> list[SearchResult]:
        if not results:
            return []

        try:
            self._load_model()
        except Exception:
            logger.warning("Reranker 模型不可用，返回原始排序")
            return results[:top_n]

        pairs = [(query, result.content) for result in results]
        scores = self._model.predict(pairs)

        scored_results = sorted(
            zip(results, scores), key=lambda x: x[1], reverse=True
        )

        return [
            SearchResult(
                content=result.content,
                metadata=result.metadata,
                chunk_index=result.chunk_index,
                score=float(score),
            )
            for result, score in scored_results[:top_n]
        ]
