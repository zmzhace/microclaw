"""MCP 管理器"""

import asyncio
from typing import Dict, List

from loguru import logger

from src.core.config import MCPConfig
from src.mcp.client import MCPClient
from src.mcp.tool import MCPToolWrapper
from src.tools.base import Tool


class MCPManager:
    """MCP 管理器"""

    def __init__(self, config: MCPConfig):
        self.config = config
        self.clients: Dict[str, MCPClient] = {}

    async def start(self) -> None:
        """启动所有 MCP 服务器"""
        logger.info(f"Starting {len(self.config.servers)} MCP server(s)")
        
        tasks = []
        for name, server_config in self.config.servers.items():
            if server_config.disabled:
                logger.info(f"MCP server {name} is disabled, skipping")
                continue
            
            client = MCPClient(
                name=name,
                command=server_config.command,
                args=server_config.args,
                env=server_config.env,
            )
            self.clients[name] = client
            tasks.append(client.start())
        
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        
        logger.info(f"Started {len(self.clients)} MCP server(s)")

    async def stop(self) -> None:
        """停止所有 MCP 服务器"""
        logger.info("Stopping MCP servers")
        
        tasks = []
        for client in self.clients.values():
            tasks.append(client.stop())
        
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        
        logger.info("MCP servers stopped")

    def get_all_tools(self) -> List[Tool]:
        """获取所有 MCP 工具"""
        tools = []
        for server_name, client in self.clients.items():
            for mcp_tool in client.get_tools():
                tool = MCPToolWrapper(server_name, mcp_tool, client)
                tools.append(tool)
        return tools
