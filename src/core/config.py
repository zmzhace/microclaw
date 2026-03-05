"""配置管理"""

from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings


class CoreConfig(BaseModel):
    """核心配置"""
    workspace: Path = Field(default=Path.home() / ".microclaw")
    log_level: str = "INFO"
    max_concurrent_sessions: int = 100


class ModelConfig(BaseModel):
    """模型配置"""
    name: str
    provider: str
    model: str
    api_key: Optional[str] = None
    api_base: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 4096


class ChannelConfig(BaseModel):
    """渠道配置"""
    enabled: bool = False
    settings: Dict[str, Any] = Field(default_factory=dict)


class MCPServerConfig(BaseModel):
    """MCP 服务器配置"""
    command: str
    args: List[str] = Field(default_factory=list)
    env: Dict[str, str] = Field(default_factory=dict)
    disabled: bool = False
    auto_approve: List[str] = Field(default_factory=list)


class MCPConfig(BaseModel):
    """MCP 配置"""
    servers: Dict[str, MCPServerConfig] = Field(default_factory=dict)


class Config(BaseSettings):
    """主配置"""
    core: CoreConfig = Field(default_factory=CoreConfig)
    models: List[ModelConfig] = Field(default_factory=list)
    default_model: str = "gpt4"
    channels: Dict[str, ChannelConfig] = Field(default_factory=dict)
    mcp: MCPConfig = Field(default_factory=MCPConfig)

    @classmethod
    def from_yaml(cls, path: str | Path) -> "Config":
        """从 YAML 文件加载配置"""
        with open(path) as f:
            data = yaml.safe_load(f)
        return cls(**data)

    def get_model(self, name: Optional[str] = None) -> ModelConfig:
        """获取模型配置"""
        model_name = name or self.default_model
        for model in self.models:
            if model.name == model_name:
                return model
        raise ValueError(f"Model {model_name} not found")

    def get_channel(self, name: str) -> ChannelConfig:
        """获取渠道配置"""
        if name not in self.channels:
            raise ValueError(f"Channel {name} not found")
        return self.channels[name]
