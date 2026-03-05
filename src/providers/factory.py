"""提供商工厂"""

from src.core.config import ModelConfig
from src.providers.anthropic import AnthropicProvider
from src.providers.base import BaseProvider
from src.providers.openai import OpenAIProvider


class ProviderFactory:
    """提供商工厂"""

    _providers = {
        "openai": OpenAIProvider,
        "anthropic": AnthropicProvider,
    }

    @classmethod
    def create(cls, config: ModelConfig) -> BaseProvider:
        """创建提供商实例"""
        provider_class = cls._providers.get(config.provider, OpenAIProvider)
        
        return provider_class({
            "api_key": config.api_key,
            "api_base": config.api_base,
            "model": config.model,
            "temperature": config.temperature,
            "max_tokens": config.max_tokens,
        })

    @classmethod
    def register(cls, name: str, provider_class: type[BaseProvider]) -> None:
        """注册新的提供商"""
        cls._providers[name] = provider_class
