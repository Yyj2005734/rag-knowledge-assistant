"""Embedding 工厂"""

from src.embedding.base import BaseEmbedding, EmbeddingConfig
from src.embedding.local import LocalEmbedding


class EmbeddingFactory:
    """Embedding 工厂，根据配置创建 Embedding 实例"""

    # 已注册的 provider 映射
    _providers: dict[str, type[BaseEmbedding]] = {
        "local": LocalEmbedding,
    }

    @classmethod
    def create(cls, config: EmbeddingConfig) -> BaseEmbedding:
        """
        根据配置创建 Embedding 实例

        Args:
            config: Embedding 配置

        Returns:
            Embedding 实例

        Raises:
            ValueError: 不支持的 provider
        """
        provider = config.provider.lower()
        if provider not in cls._providers:
            raise ValueError(
                f"不支持的 Embedding provider: {provider}，"
                f"支持的 provider: {cls.supported_providers()}"
            )
        return cls._providers[provider](config)

    @classmethod
    def supported_providers(cls) -> list[str]:
        """
        返回所有支持的 provider

        Returns:
            支持的 provider 列表
        """
        return list(cls._providers.keys())
