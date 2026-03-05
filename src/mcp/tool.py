"""MCP 工具包装器"""

from typing import Any, Dict

from src.mcp.client import MCPClient, MCPTool
from src.tools.base import Tool


class MCPToolWrapper(Tool):
    """MCP 工具包装器"""

    def __init__(self, server_name: str, mcp_tool: MCPTool, client: MCPClient):
        self.server_name = server_name
        self.mcp_tool = mcp_tool
        self.client = client
        self.name = f"mcp_{server_name}_{mcp_tool.name}"
        self.description = f"[MCP:{server_name}] {mcp_tool.description}"

    async def execute(self, **kwargs: Any) -> Any:
        """执行工具"""
        return await self.client.call_tool(self.mcp_tool.name, kwargs)

    def get_schema(self) -> Dict[str, Any]:
        """获取 schema"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.mcp_tool.input_schema,
            },
        }
