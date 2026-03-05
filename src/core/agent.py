"""Agent 抽象 - 轻量级多 Agent 支持"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional

from loguru import logger

from src.core.session import SessionManager
from src.tools.registry import ToolRegistry


@dataclass
class AgentConfig:
    """Agent 配置"""
    agent_id: str
    workspace: Path
    model: Optional[str] = None  # None 表示使用全局默认
    description: str = ""
    
    # 工具策略
    allowed_tools: Optional[list[str]] = None  # None 表示允许所有
    denied_tools: list[str] = field(default_factory=list)
    
    # Session 配置
    max_history: int = 20
    auto_compress: bool = True
    persist_sessions: bool = False
    
    # 其他配置
    metadata: Dict[str, Any] = field(default_factory=dict)


class Agent:
    """
    轻量级 Agent 实现
    
    每个 Agent 有：
    - 独立的 workspace
    - 独立的 session manager
    - 独立的 tool registry（共享工具，但可以有不同的策略）
    - 独立的配置
    """
    
    def __init__(self, config: AgentConfig):
        self.config = config
        self.agent_id = config.agent_id
        self.workspace = config.workspace
        
        # 确保 workspace 存在
        self.workspace.mkdir(parents=True, exist_ok=True)
        
        # 创建独立的 session manager
        self.sessions = SessionManager()
        
        # 创建独立的 tool registry（稍后会从全局复制）
        self.tools = ToolRegistry()
        
        logger.info(f"Agent '{self.agent_id}' initialized at {self.workspace}")
    
    def get_model(self, default: Optional[str] = None) -> Optional[str]:
        """获取 Agent 使用的模型"""
        return self.config.model or default
    
    def is_tool_allowed(self, tool_name: str) -> bool:
        """检查工具是否允许使用"""
        # 如果在拒绝列表中，直接拒绝
        if tool_name in self.config.denied_tools:
            return False
        
        # 如果没有允许列表，允许所有（除了拒绝的）
        if self.config.allowed_tools is None:
            return True
        
        # 检查是否在允许列表中
        return tool_name in self.config.allowed_tools
    
    def get_allowed_tools(self) -> list[str]:
        """获取允许的工具列表"""
        all_tools = self.tools.get_schemas()
        
        if self.config.allowed_tools is None:
            # 允许所有，除了拒绝的
            return [
                tool["name"] 
                for tool in all_tools 
                if tool["name"] not in self.config.denied_tools
            ]
        else:
            # 只允许白名单中的，且不在拒绝列表中
            return [
                tool_name 
                for tool_name in self.config.allowed_tools 
                if tool_name not in self.config.denied_tools
            ]
    
    def get_tool_schemas(self) -> list[Dict[str, Any]]:
        """获取允许的工具 schemas"""
        allowed = set(self.get_allowed_tools())
        all_schemas = self.tools.get_schemas()
        
        return [
            schema 
            for schema in all_schemas 
            if schema["name"] in allowed
        ]
    
    def get_info(self) -> Dict[str, Any]:
        """获取 Agent 信息"""
        return {
            "agent_id": self.agent_id,
            "workspace": str(self.workspace),
            "model": self.config.model,
            "description": self.config.description,
            "sessions": len(self.sessions.sessions),
            "tools": len(self.get_allowed_tools()),
            "metadata": self.config.metadata,
        }
    
    def __repr__(self) -> str:
        return f"Agent(id={self.agent_id}, workspace={self.workspace})"
