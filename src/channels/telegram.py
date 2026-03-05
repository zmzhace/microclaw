"""Telegram 渠道"""

from typing import Any, Dict

from loguru import logger
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters

from src.channels.base import BaseChannel
from src.core.executor import Executor


class TelegramChannel(BaseChannel):
    """Telegram 渠道"""

    def __init__(self, config: Dict[str, Any], executor: Executor):
        super().__init__("telegram", config, executor)
        self.token = config.get("token")
        self.allowed_users = set(config.get("allowed_users", []))
        self.app: Application | None = None

    async def start(self) -> None:
        """启动 Telegram bot"""
        logger.info("=" * 60)
        logger.info("Initializing Telegram Channel...")
        logger.info(f"  Token: {self.token[:10]}...{self.token[-5:]}")
        logger.info(f"  Allowed users: {self.allowed_users if self.allowed_users else 'All users'}")
        
        self.app = Application.builder().token(self.token).build()
        
        # 注册处理器
        self.app.add_handler(CommandHandler("start", self._handle_start))
        self.app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self._handle_message))
        logger.info("  Message handlers registered")
        
        # 启动 bot
        await self.app.initialize()
        await self.app.start()
        await self.app.updater.start_polling()
        
        logger.info("=" * 60)
        logger.info("✓ Telegram bot is ready and polling for messages!")
        logger.info("=" * 60)

    async def stop(self) -> None:
        """停止 Telegram bot"""
        if self.app:
            await self.app.updater.stop()
            await self.app.stop()
            await self.app.shutdown()
        logger.info("Telegram channel stopped")

    async def send_message(self, chat_id: str, content: str) -> None:
        """发送消息"""
        if self.app:
            await self.app.bot.send_message(chat_id=chat_id, text=content)

    async def _handle_start(self, update: Update, context: Any) -> None:
        """处理 /start 命令"""
        await update.message.reply_text("你好！我是 MicroClaw 🦐")

    async def _handle_message(self, update: Update, context: Any) -> None:
        """处理消息"""
        if not update.message or not update.message.text:
            return
        
        user_id = str(update.effective_user.id)
        chat_id = str(update.effective_chat.id)
        username = update.effective_user.username or "Unknown"
        content = update.message.text
        
        logger.info("─" * 60)
        logger.info(f"[Telegram] New message from @{username} (ID: {user_id})")
        logger.info(f"[Telegram] Content: {content[:100]}{'...' if len(content) > 100 else ''}")
        
        # 检查权限
        if self.allowed_users and int(user_id) not in self.allowed_users:
            logger.warning(f"[Telegram] Unauthorized user: {user_id} (@{username})")
            await update.message.reply_text("抱歉，你没有权限使用此 bot。")
            return
        
        # 处理消息
        logger.info(f"[Telegram] Processing message...")
        response = await self.process_message(
            user_id=user_id,
            chat_id=chat_id,
            content=content,
        )
        
        # 发送响应
        logger.info(f"[Telegram] Sending response ({len(response.content)} chars)")
        await update.message.reply_text(response.content)
        logger.info(f"[Telegram] ✓ Response sent successfully")
        logger.info("─" * 60)
