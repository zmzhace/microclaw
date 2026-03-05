"""Slack 渠道适配器"""

from typing import Optional

from loguru import logger
from slack_bolt.adapter.socket_mode.async_handler import AsyncSocketModeHandler
from slack_bolt.async_app import AsyncApp

from src.channels.base import BaseChannel, Message
from src.core.executor import Executor


class SlackChannel(BaseChannel):
    """Slack 渠道"""

    def __init__(self, config: dict, executor: Executor):
        super().__init__("slack", config, executor)
        self.app: Optional[AsyncApp] = None
        self.handler: Optional[AsyncSocketModeHandler] = None
        
        self.bot_token = config.get("bot_token")
        self.app_token = config.get("app_token")
        
        if not self.bot_token or not self.app_token:
            raise ValueError("Slack bot_token and app_token are required")

    async def start(self) -> None:
        """启动 Slack 应用"""
        self.app = AsyncApp(token=self.bot_token)
        
        @self.app.event("message")
        async def handle_message(event, say):
            # 忽略机器人消息
            if event.get("bot_id"):
                return
            
            # 转换为内部消息格式
            msg = Message(
                channel=self.name,
                chat_id=event["channel"],
                user_id=event["user"],
                content=event.get("text", ""),
                metadata={
                    "team_id": event.get("team"),
                    "thread_ts": event.get("thread_ts"),
                },
            )
            
            # 处理消息
            response = await self.process_message(msg)
            
            # 发送响应
            if response:
                await say(text=response, thread_ts=event.get("ts"))
        
        # 启动 Socket Mode
        self.handler = AsyncSocketModeHandler(self.app, self.app_token)
        await self.handler.start_async()
        
        logger.info("Slack bot started")

    async def stop(self) -> None:
        """停止 Slack 应用"""
        if self.handler:
            await self.handler.close_async()

    async def send_message(self, chat_id: str, content: str) -> None:
        """发送消息"""
        if not self.app:
            logger.error("Slack app not initialized")
            return
        
        try:
            await self.app.client.chat_postMessage(
                channel=chat_id,
                text=content,
            )
        except Exception as e:
            logger.error(f"Failed to send Slack message: {e}")
