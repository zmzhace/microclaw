"""Discord 渠道适配器"""

import asyncio
from typing import Optional

import discord
from loguru import logger

from src.channels.base import BaseChannel, Message
from src.core.executor import Executor


class DiscordChannel(BaseChannel):
    """Discord 渠道"""

    def __init__(self, config: dict, executor: Executor):
        super().__init__("discord", config, executor)
        self.client: Optional[discord.Client] = None
        self.token = config.get("token")
        
        if not self.token:
            raise ValueError("Discord token is required")

    async def start(self) -> None:
        """启动 Discord 客户端"""
        intents = discord.Intents.default()
        intents.message_content = True
        
        self.client = discord.Client(intents=intents)
        
        @self.client.event
        async def on_ready():
            logger.info(f"Discord bot logged in as {self.client.user}")
        
        @self.client.event
        async def on_message(discord_msg: discord.Message):
            # 忽略自己的消息
            if discord_msg.author == self.client.user:
                return
            
            # 检查是否需要响应
            mention_only = self.config.get("mention_only", False)
            if mention_only and not self.client.user.mentioned_in(discord_msg):
                return
            
            # 转换为内部消息格式
            msg = Message(
                channel=self.name,
                chat_id=str(discord_msg.channel.id),
                user_id=str(discord_msg.author.id),
                content=discord_msg.content,
                metadata={
                    "guild_id": str(discord_msg.guild.id) if discord_msg.guild else None,
                    "author_name": str(discord_msg.author),
                },
            )
            
            # 处理消息
            await self.process_message(msg)
        
        # 启动客户端
        await self.client.start(self.token)

    async def stop(self) -> None:
        """停止 Discord 客户端"""
        if self.client:
            await self.client.close()

    async def send_message(self, chat_id: str, content: str) -> None:
        """发送消息"""
        if not self.client:
            logger.error("Discord client not initialized")
            return
        
        try:
            channel = self.client.get_channel(int(chat_id))
            if channel:
                await channel.send(content)
            else:
                logger.error(f"Channel not found: {chat_id}")
        except Exception as e:
            logger.error(f"Failed to send Discord message: {e}")
