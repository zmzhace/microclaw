"""渠道基类"""

from abc import ABC, abstractmethod
from typing import Any, Dict

from loguru import logger

from src.core.executor import Request, Response
from src.core.orchestrator import Orchestrator


class Message:
    """渠道消息对象"""
    def __init__(
        self,
        channel: str,
        chat_id: str,
        user_id: str,
        content: str,
        metadata: Dict[str, Any] | None = None,
    ):
        self.channel = channel
        self.chat_id = chat_id
        self.user_id = user_id
        self.content = content
        self.metadata = metadata or {}


class BaseChannel(ABC):
    """渠道基类"""

    def __init__(self, name: str, config: Dict[str, Any], orchestrator: Orchestrator):
        self.name = name
        self.config = config
        self.orchestrator = orchestrator

    @abstractmethod
    async def start(self) -> None:
        """启动渠道"""
        pass

    @abstractmethod
    async def stop(self) -> None:
        """停止渠道"""
        pass

    @abstractmethod
    async def send_message(self, chat_id: str, content: str) -> None:
        """发送消息"""
        pass

    async def process_message(
        self,
        user_id: str,
        chat_id: str,
        content: str,
        context: Dict[str, Any] | None = None,
    ) -> Response:
        """处理消息（通用逻辑）"""
        request = Request(
            session_id=f"{self.name}:{chat_id}",
            user_id=user_id,
            channel=self.name,
            content=content,
            context=context or {},
        )
        
        try:
            response = await self.orchestrator.process(request)
            return response
        except Exception as e:
            logger.error(f"Error processing message: {e}")
            return Response(content=f"Sorry, an error occurred while processing the message: {str(e)}")
