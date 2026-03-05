"""通用 Webhook 渠道适配器"""

import asyncio
from typing import Optional

from aiohttp import web
from loguru import logger

from src.channels.base import BaseChannel, Message
from src.core.executor import Executor


class WebhookChannel(BaseChannel):
    """通用 Webhook 渠道"""

    def __init__(self, config: dict, executor: Executor):
        super().__init__("webhook", config, executor)
        self.host = config.get("host", "0.0.0.0")
        self.port = config.get("port", 8080)
        self.path = config.get("path", "/webhook")
        self.app: Optional[web.Application] = None
        self.runner: Optional[web.AppRunner] = None

    async def start(self) -> None:
        """启动 Webhook 服务器"""
        self.app = web.Application()
        self.app.router.add_post(self.path, self.handle_webhook)
        
        self.runner = web.AppRunner(self.app)
        await self.runner.setup()
        
        site = web.TCPSite(self.runner, self.host, self.port)
        await site.start()
        
        logger.info(f"Webhook server started on http://{self.host}:{self.port}{self.path}")
        
        # 保持运行
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            pass

    async def stop(self) -> None:
        """停止 Webhook 服务器"""
        if self.runner:
            await self.runner.cleanup()

    async def handle_webhook(self, request: web.Request) -> web.Response:
        """处理 Webhook 请求"""
        try:
            data = await request.json()
            
            # 提取消息信息
            msg = Message(
                channel=self.name,
                chat_id=data.get("chat_id", "webhook"),
                user_id=data.get("user_id", "unknown"),
                content=data.get("message", ""),
                metadata=data.get("metadata", {}),
            )
            
            # 处理消息
            response = await self.process_message(msg)
            
            return web.json_response({
                "status": "success",
                "response": response,
            })
            
        except Exception as e:
            logger.error(f"Webhook error: {e}")
            return web.json_response(
                {"status": "error", "message": str(e)},
                status=500,
            )

    async def send_message(self, chat_id: str, content: str) -> None:
        """Webhook 不支持主动发送消息"""
        logger.warning("Webhook channel does not support sending messages")
