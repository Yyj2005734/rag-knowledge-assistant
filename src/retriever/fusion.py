"""RRF（Reciprocal Rank Fusion）融合排序"""

from src.vectorstore.base import SearchResult


class RRFFusion:
    """将多路检索结果按 RRF 算法融合"""

    def __init__(self, vector_weight: float = 0.5, bm25_weight: float = 0.5) -> None:
        """
        初始化 RRF 融合器

        Args:
            vector_weight: 向量检索权重
            bm25_weight: BM25 检索权重
        """
        self._weights = [vector_weight, bm25_weight]

    def fuse(
        self,
        results_list: list[list[SearchResult]],
        k: int = 60,
    ) -> list[SearchResult]:
        """
        将多路检索结果按 RRF 分数融合

        公式: score = Σ weight_i / (k + rank_i)
        其中 rank_i 从 1 开始

        Args:
            results_list: 多路检索结果列表
            k: RRF 常数，默认 60

        Returns:
            融合后的结果列表，按 RRF 分数降序排列
        """
        # 去重键: (content, chunk_index)
        doc_scores: dict[tuple[str, int], float] = {}
        doc_map: dict[tuple[str, int], SearchResult] = {}

        for results, weight in zip(results_list, self._weights):
            for rank, result in enumerate(results, start=1):
                key = (result.content, result.chunk_index)
                rrf_score = weight / (k + rank)

                if key in doc_scores:
                    doc_scores[key] += rrf_score
                else:
                    doc_scores[key] = rrf_score
                    doc_map[key] = result

        # 按 RRF 分数降序排序
        sorted_keys = sorted(doc_scores.keys(), key=lambda k: doc_scores[k], reverse=True)

        return [
            SearchResult(
                content=doc_map[key].content,
                metadata=doc_map[key].metadata,
                chunk_index=doc_map[key].chunk_index,
                score=doc_scores[key],
            )
            for key in sorted_keys
        ]
