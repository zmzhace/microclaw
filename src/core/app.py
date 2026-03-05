"""主应用"""

import asyncio
from pathlib import Path
from typing import Dict, Optional

from loguru import logger

from src.channels.base import BaseChannel
from src.core.agent_manager import AgentManager
from src.core.config import Config
from src.core.events import get_event_bus
from src.core.executor import Executor
from src.core.orchestrator import Orchestrator
from src.mcp.manager import MCPManager
from src.tools.base import Tool


# 全局应用实例（用于命令系统）
_app_instance: Optional["MicroClaw"] = None


def get_app() -> "MicroClaw":
    """获取全局应用实例"""
    if _app_instance is None:
        raise RuntimeError("App not initialized")
    return _app_instance


class MicroClaw:
    """MicroClaw 主应用（支持多 Agent）"""

    def __init__(self, config: Config):
        global _app_instance
        
        self.config = config
        
        # 创建 Agent Manager
        self.agent_manager = AgentManager(config)
        
        # 创建 Executor（传入 agent_manager）
        self.executor = Executor(config, agent_manager=self.agent_manager)
        
        # 创建 Orchestrator
        self.orchestrator = Orchestrator(config, self.agent_manager, self.executor)
        
        # 事件总线
        self.event_bus = get_event_bus()
        
        self.channels: Dict[str, BaseChannel] = {}
        self.mcp_manager: Optional[MCPManager] = None
        
        # 设置全局实例
        _app_instance = self
        
        # 配置日志
        logger.remove()
        logger.add(
            lambda msg: print(msg, end=""),
            level=config.core.log_level,
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
        )
        
        # 创建工作空间
        config.core.workspace.mkdir(parents=True, exist_ok=True)
        
        logger.info("MicroClaw initialized")

    @classmethod
    def from_config(cls, config_path: str | Path) -> "MicroClaw":
        """从配置文件创建实例"""
        config = Config.from_yaml(config_path)
        return cls(config)

    def register_tool(self, tool: Tool) -> None:
        """注册工具到全局和所有 Agent"""
        # 注册到全局
        self.executor.tools.register(tool)
        
        # 注册到所有 Agent
        for agent in self.agent_manager.agents.values():
            agent.tools.register(tool)
        
        logger.info(f"Registered tool: {tool.name}")

    def register_channel(self, name: str, channel: BaseChannel) -> None:
        """注册渠道"""
        self.channels[name] = channel
        logger.info(f"Registered channel: {name}")

    async def start(self) -> None:
        """启动应用"""
        logger.info("=" * 60)
        logger.info("Starting MicroClaw (Multi-Agent Edition)...")
        logger.info(f"Workspace: {self.config.core.workspace}")
        logger.info(f"Log level: {self.config.core.log_level}")
        logger.info(f"Default model: {self.config.default_model}")
        logger.info(f"Agents: {len(self.agent_manager.agents)}")
        logger.info("=" * 60)
        
        # 初始化 MCP
        if self.config.mcp.servers:
            logger.info(f"Initializing {len(self.config.mcp.servers)} MCP servers...")
            self.mcp_manager = MCPManager(self.config.mcp)
            await self.mcp_manager.start()
            
            # 注册 MCP 工具
            mcp_tools = self.mcp_manager.get_all_tools()
            for tool in mcp_tools:
                self.register_tool(tool)
            logger.info(f"Registered {len(mcp_tools)} MCP tools")
        
        # 显示已注册的工具
        all_tools = self.executor.tools.get_schemas()
        logger.info(f"Total tools available: {len(all_tools)}")
        for tool_schema in all_tools:
            # 处理嵌套的 schema 格式
            if "function" in tool_schema:
                func = tool_schema["function"]
                name = func.get("name", "unknown")
                desc = func.get("description", "No description")
            else:
                name = tool_schema.get("name", "unknown")
                desc = tool_schema.get("description", "No description")
            logger.info(f"  - {name}: {desc[:60]}")
        
        # 启动所有渠道
        tasks = []
        enabled_channels = []
        for name, channel in self.channels.items():
            channel_config = self.config.channels.get(name)
            if channel_config and channel_config.enabled:
                logger.info(f"Starting channel: {name}")
                enabled_channels.append(name)
                tasks.append(channel.start())
        
        if not tasks:
            logger.warning("No channels enabled")
            return
        
        logger.info(f"Enabled channels: {', '.join(enabled_channels)}")
        logger.info("=" * 60)
        logger.info("MicroClaw is ready!")
        logger.info("=" * 60)
        
        # 等待所有渠道
        try:
            await asyncio.gather(*tasks)
        except KeyboardInterrupt:
            logger.info("Received interrupt signal")
        finally:
            await self.stop()

    async def stop(self) -> None:
        """停止应用"""
        logger.info("Stopping MicroClaw...")
        
        # 停止所有渠道
        for name, channel in self.channels.items():
            logger.info(f"Stopping channel: {name}")
            await channel.stop()
        
        # 停止 MCP
        if self.mcp_manager:
            await self.mcp_manager.stop()
        
        # 关闭执行器
        await self.executor.close()
        
        logger.info("MicroClaw stopped")
