"""AI 提供商基类"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class BaseProvider(ABC):
    """AI 提供商基类"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config

    @abstractmethod
    async def chat(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        发送聊天请求
        
        Args:
            messages: 消息列表
            tools: 工具定义列表
            
        Returns:
            响应字典，包含 content 和可选的 tool_calls
        """
        pass

    async def close(self) -> None:
        """关闭提供商连接"""
        pass
