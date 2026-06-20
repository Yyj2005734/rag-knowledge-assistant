"""配置加载器"""

import os
from dataclasses import dataclass, field

import yaml


@dataclass
class ChunkConfig:
    """文本分块配置"""
    chunk_size: int = 800
    chunk_overlap: int = 200
    separators: list[str] = field(default_factory=lambda: [
        "\n\n", "\n", "。", "！", "？", ".", "!", "?", "；", ";", " "
    ])


@dataclass
class EmbeddingConfig:
    """Embedding 配置"""
    provider: str = "local"                     # 提供商，"local" 或 "openai"
    model_path: str = "models/bge-small-zh-v1.5"  # 本地模型路径
    batch_size: int = 32                        # 批处理大小
    device: str = "cpu"                         # 设备，"cpu" 或 "cuda"


@dataclass
class StoreConfig:
    """向量存储配置"""
    persist_dir: str = ".rag/vectorstore"       # 持久化目录
    collection_name: str = "knowledge_rag"      # 集合名称


@dataclass
class BM25Config:
    """BM25 关键词检索配置"""
    tokenizer: str = "jieba"     # 分词器选择
    top_k: int = 10              # BM25 返回结果数量


@dataclass
class RerankerConfig:
    """Reranker 重排序配置"""
    model: str = "models/bge-reranker-base"  # 模型路径/名称
    top_n: int = 5              # 重排序后保留数量


@dataclass
class HybridConfig:
    """混合检索配置"""
    vector_weight: float = 0.5  # 向量检索权重
    bm25_weight: float = 0.5    # BM25 检索权重
    rrf_k: int = 60             # RRF 常数 k


@dataclass
class LLMConfig:
    """LLM 配置"""
    base_url: str = "https://api.deepseek.com"  # API 地址
    model: str = "deepseek-chat"                 # 模型名称
    api_key: str = ""                            # API 密钥
    max_tokens: int = 2048                       # 最大生成长度


@dataclass
class TavilyConfig:
    """Tavily 搜索配置"""
    api_key: str = ""                            # API 密钥（必填）
    max_results: int = 10                        # 最大返回结果数
    search_depth: str = "basic"                  # 搜索深度：basic/advanced


@dataclass
class ToolsConfig:
    """工具模块配置"""
    rerank_threshold: float = 0.3                # Reranker 过滤阈值
    enable_web_search: bool = True               # 是否启用联网搜索


@dataclass
class ChatConfig:
    """会话配置"""
    max_history: int = 10                        # 最大保留轮数


@dataclass
class ReactConfig:
    """ReAct 推理配置"""
    enabled: bool = True                         # 是否启用 ReAct
    max_tool_calls: int = 3                      # 最大工具调用轮数
    fast_path_threshold: float = 0.7             # 快速路径阈值


@dataclass
class APIConfig:
    """API 服务配置"""
    host: str = "0.0.0.0"                        # 监听地址
    port: int = 8000                             # 监听端口
    cors_origins: list[str] = field(default_factory=lambda: ["http://localhost:*"])



class ConfigLoader:
    """配置加载器，加载和管理配置参数"""

    def __init__(self, config_path: str = None):
        """
        初始化配置加载器

        Args:
            config_path: 配置文件路径，默认使用 config/default.yaml
        """
        if config_path is None:
            # 使用默认配置路径
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            config_path = os.path.join(project_root, "config", "default.yaml")

        self.config_path = config_path
        self._config = self._load_config()

    def _load_config(self) -> dict:
        """加载配置文件"""
        if not os.path.exists(self.config_path):
            print(f"警告: 配置文件不存在: {self.config_path}，使用默认配置")
            return {}

        with open(self.config_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    def get_chunk_config(self) -> ChunkConfig:
        """
        获取文本分块配置

        Returns:
            ChunkConfig 对象
        """
        chunk_data = self._config.get("chunk", {})

        return ChunkConfig(
            chunk_size=chunk_data.get("chunk_size", 800),
            chunk_overlap=chunk_data.get("chunk_overlap", 200),
            separators=chunk_data.get("separators", ChunkConfig().separators)
        )

    def get_embedding_config(self) -> EmbeddingConfig:
        """
        获取 Embedding 配置

        Returns:
            EmbeddingConfig 对象
        """
        emb_data = self._config.get("embedding", {})

        return EmbeddingConfig(
            provider=emb_data.get("provider", "local"),
            model_path=emb_data.get("model_path", "models/bge-small-zh-v1.5"),
            batch_size=emb_data.get("batch_size", 32),
            device=emb_data.get("device", "cpu")
        )

    def get_store_config(self) -> StoreConfig:
        """
        获取向量存储配置

        Returns:
            StoreConfig 对象
        """
        store_data = self._config.get("vectorstore", {})

        return StoreConfig(
            persist_dir=store_data.get("persist_dir", ".rag/vectorstore"),
            collection_name=store_data.get("collection_name", "knowledge_rag")
        )

    def get_llm_config(self) -> LLMConfig:
        """
        获取 LLM 配置

        优先使用环境变量 LLM_API_KEY，其次使用配置文件

        Returns:
            LLMConfig 对象
        """
        llm_data = self._config.get("llm", {})

        # 环境变量优先
        api_key = os.environ.get("LLM_API_KEY", "") or llm_data.get("api_key", "")

        return LLMConfig(
            base_url=llm_data.get("base_url", "https://api.deepseek.com"),
            model=llm_data.get("model", "deepseek-chat"),
            api_key=api_key,
            max_tokens=llm_data.get("max_tokens", 2048)
        )

    def get_bm25_config(self) -> BM25Config:
        """
        获取 BM25 关键词检索配置

        Returns:
            BM25Config 对象
        """
        bm25_data = self._config.get("bm25", {})

        return BM25Config(
            tokenizer=bm25_data.get("tokenizer", "jieba"),
            top_k=bm25_data.get("top_k", 10)
        )

    def get_reranker_config(self) -> RerankerConfig:
        """
        获取 Reranker 重排序配置

        Returns:
            RerankerConfig 对象
        """
        reranker_data = self._config.get("reranker", {})

        return RerankerConfig(
            model=reranker_data.get("model", "models/bge-reranker-base"),
            top_n=reranker_data.get("top_n", 5)
        )

    def get_hybrid_config(self) -> HybridConfig:
        """
        获取混合检索配置

        Returns:
            HybridConfig 对象
        """
        hybrid_data = self._config.get("hybrid", {})

        return HybridConfig(
            vector_weight=hybrid_data.get("vector_weight", 0.5),
            bm25_weight=hybrid_data.get("bm25_weight", 0.5),
            rrf_k=hybrid_data.get("rrf_k", 60)
        )

    def get_tavily_config(self) -> TavilyConfig:
        """
        获取 Tavily 搜索配置

        Returns:
            TavilyConfig 对象
        """
        tavily_data = self._config.get("tavily", {})

        # 环境变量优先
        api_key = os.environ.get("TAVILY_API_KEY", "") or tavily_data.get("api_key", "")

        return TavilyConfig(
            api_key=api_key,
            max_results=tavily_data.get("max_results", 10),
            search_depth=tavily_data.get("search_depth", "basic")
        )

    def get_tools_config(self) -> ToolsConfig:
        """
        获取工具模块配置

        Returns:
            ToolsConfig 对象
        """
        tools_data = self._config.get("tools", {})

        return ToolsConfig(
            rerank_threshold=tools_data.get("rerank_threshold", 0.3),
            enable_web_search=tools_data.get("enable_web_search", True)
        )

    def get_chat_config(self) -> ChatConfig:
        """
        获取会话配置

        Returns:
            ChatConfig 对象
        """
        chat_data = self._config.get("chat", {})

        return ChatConfig(
            max_history=chat_data.get("max_history", 10)
        )

    def get_react_config(self) -> ReactConfig:
        """
        获取 ReAct 推理配置

        Returns:
            ReactConfig 对象
        """
        react_data = self._config.get("react", {})

        return ReactConfig(
            enabled=react_data.get("enabled", True),
            max_tool_calls=react_data.get("max_tool_calls", 3),
            fast_path_threshold=react_data.get("fast_path_threshold", 0.7)
        )

    def get_api_config(self) -> APIConfig:
        """
        获取 API 服务配置

        Returns:
            APIConfig 对象
        """
        api_data = self._config.get("api", {})

        return APIConfig(
            host=api_data.get("host", "0.0.0.0"),
            port=api_data.get("port", 8000),
            cors_origins=api_data.get("cors_origins", ["http://localhost:*"])
        )

