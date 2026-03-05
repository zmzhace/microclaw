"""工具注册表"""

import json
from typing import Any, Dict, List

from loguru import logger

from src.tools.base import Tool


class ToolRegistry:
    """工具注册表"""

    def __init__(self):
        self.tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        """注册工具"""
        self.tools[tool.name] = tool
        logger.debug(f"Registered tool: {tool.name}")

    def get(self, name: str) -> Tool | None:
        """获取工具"""
        return self.tools.get(name)

    def get_schemas(self) -> List[Dict[str, Any]]:
        """获取所有工具的 schema"""
        return [tool.get_schema() for tool in self.tools.values()]

    async def execute(self, name: str, arguments: str | Dict[str, Any]) -> Any:
        """执行工具"""
        tool = self.get(name)
        if not tool:
            raise ValueError(f"Tool {name} not found")
        
        # 解析参数
        if isinstance(arguments, str):
            args = json.loads(arguments)
        else:
            args = arguments
        
        logger.debug(f"Executing tool: {name} with args: {args}")
        return await tool.execute(**args)
