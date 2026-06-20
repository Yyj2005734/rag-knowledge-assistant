"""联网搜索工具"""

import logging

import requests

from src.config.loader import ConfigLoader, TavilyConfig, ToolsConfig
from src.retriever.reranker import CrossEncoderReranker
from src.tools.base import BaseTool, ToolResult

logger = logging.getLogger(__name__)


class WebSearchTool(BaseTool):
    """Tavily 联网搜索工具"""

    def __init__(self, config_loader: ConfigLoader) -> None:
        """
        初始化工具

        Args:
            config_loader: 配置加载器实例
        """
        super().__init__()
        self._tavily_config = config_loader.get_tavily_config()
        self._tools_config = config_loader.get_tools_config()
        self._reranker_config = config_loader.get_reranker_config()
        self._reranker: CrossEncoderReranker | None = None

    @property
    def name(self) -> str:
        return "web_search"

    @property
    def description(self) -> str:
        return "联网搜索，获取互联网上的最新信息"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "搜索关键词"
                },
                "max_results": {
                    "type": "integer",
                    "description": "最大返回结果数，默认 5",
                    "default": 5
                }
            },
            "required": ["query"]
        }

    def execute(self, query: str, max_results: int = 5) -> ToolResult:
        """
        执行联网搜索

        Args:
            query: 搜索关键词
            max_results: 最大返回结果数

        Returns:
            ToolResult
        """
        # 检查 API key
        if not self._tavily_config.api_key:
            return ToolResult(
                success=False,
                output="",
                error="Tavily API key 未配置，请设置 config.yaml 中的 tavily.api_key 或环境变量 TAVILY_API_KEY"
            )

        # 检查是否启用联网搜索
        if not self._tools_config.enable_web_search:
            return ToolResult(
                success=False,
                output="",
                error="联网搜索已禁用，请在 config.yaml 中设置 tools.enable_web_search: true"
            )

        try:
            logger.info(f"WebSearch 查询: {query}")
            # 调用 Tavily Search API
            response = requests.post(
                "https://api.tavily.com/search",
                json={
                    "api_key": self._tavily_config.api_key,
                    "query": query,
                    "max_results": max_results,
                    "search_depth": self._tavily_config.search_depth,
                },
                timeout=30
            )
            response.raise_for_status()
            data = response.json()

            # 提取搜索结果
            results = data.get("results", [])

            if not results:
                return ToolResult(
                    success=True,
                    output="未找到相关搜索结果",
                    metadata={"query": query, "results": []}
                )

            # Reranker 过滤（可选）
            if self._tools_config.rerank_threshold > 0:
                results = self._rerank_results(query, results)

            # 拼接结果
            output_parts = []
            metadata_results = []

            for i, result in enumerate(results):
                title = result.get("title", "")
                url = result.get("url", "")
                snippet = result.get("content", "")
                score = result.get("score", 0)

                output_parts.append(
                    f"【{i+1}】{title}\n"
                    f"来源: {url}\n"
                    f"摘要: {snippet}\n"
                    f"[来源: 网络搜索]"
                )

                metadata_results.append({
                    "title": title,
                    "url": url,
                    "score": score
                })

            output = "\n\n".join(output_parts)

            return ToolResult(
                success=True,
                output=output,
                metadata={
                    "query": query,
                    "results": metadata_results,
                    "count": len(results),
                    "raw_output": output,  # 保存原始输出用于验证
                }
            )

        except requests.RequestException as e:
            logger.error("Tavily API 调用失败: %s", e)
            return ToolResult(
                success=False,
                output="",
                error=f"搜索请求失败: {str(e)}"
            )
        except Exception as e:
            logger.error("搜索过程出错: %s", e)
            return ToolResult(
                success=False,
                output="",
                error=f"搜索过程出错: {str(e)}"
            )

    def _rerank_results(self, query: str, results: list[dict]) -> list[dict]:
        """
        使用 Reranker 过滤低分结果

        Args:
            query: 查询文本
            results: 搜索结果列表

        Returns:
            过滤后的结果列表
        """
        # 懒加载 Reranker
        if self._reranker is None:
            try:
                self._reranker = CrossEncoderReranker(self._reranker_config.model)
            except Exception as e:
                logger.debug("Reranker 加载失败，跳过过滤: %s", e)
                return results

        # 构建 SearchResult 用于 rerank
        from src.metadata.extractor import DocumentMeta
        from src.vectorstore.base import SearchResult

        search_results = []
        for result in results:
            search_results.append(SearchResult(
                content=result.get("content", ""),
                metadata=DocumentMeta(
                    filename=result.get("title", ""),
                    filepath=result.get("url", ""),
                    suffix=""
                ),
                chunk_index=0,
                score=result.get("score", 0)
            ))

        # Rerank
        reranked = self._reranker.rerank(
            query, search_results, top_n=len(search_results)
        )

        # 过滤低分结果
        threshold = self._tools_config.rerank_threshold
        filtered = [
            results[i]
            for i, sr in enumerate(reranked)
            if sr.score >= threshold
        ]

        return filtered
