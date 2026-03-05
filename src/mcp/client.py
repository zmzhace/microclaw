"""MCP 客户端"""

import asyncio
import json
from typing import Any, Dict, List, Optional

from loguru import logger


class MCPTool:
    """MCP 工具"""
    def __init__(self, name: str, description: str, input_schema: Dict[str, Any]):
        self.name = name
        self.description = description
        self.input_schema = input_schema


class MCPClient:
    """MCP 客户端"""

    def __init__(self, name: str, command: str, args: List[str], env: Dict[str, str]):
        self.name = name
        self.command = command
        self.args = args
        self.env = env
        self.process: Optional[asyncio.subprocess.Process] = None
        self.tools: List[MCPTool] = []
        self.msg_id = 0
        self.pending: Dict[int, asyncio.Future] = {}

    async def start(self) -> None:
        """启动 MCP 服务器"""
        logger.info(f"Starting MCP server: {self.name}")
        
        # 启动进程
        self.process = await asyncio.create_subprocess_exec(
            self.command,
            *self.args,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env={**self.env} if self.env else None,
        )
        
        # 启动读取任务
        asyncio.create_task(self._read_loop())
        asyncio.create_task(self._read_stderr())
        
        # 初始化
        await self._initialize()
        
        # 列出工具
        await self._list_tools()
        
        logger.info(f"MCP server {self.name} started with {len(self.tools)} tools")

    async def stop(self) -> None:
        """停止 MCP 服务器"""
        if self.process:
            self.process.terminate()
            await self.process.wait()
        logger.info(f"MCP server {self.name} stopped")

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Any:
        """调用工具"""
        result = await self._call("tools/call", {
            "name": tool_name,
            "arguments": arguments,
        })
        
        if "content" in result and len(result["content"]) > 0:
            return result["content"][0].get("text", "")
        return ""

    def get_tools(self) -> List[MCPTool]:
        """获取工具列表"""
        return self.tools

    async def _initialize(self) -> None:
        """初始化连接"""
        await self._call("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "clientInfo": {"name": "microclaw", "version": "2.0.0"},
        })

    async def _list_tools(self) -> None:
        """列出工具"""
        result = await self._call("tools/list", None)
        self.tools = [
            MCPTool(
                name=tool["name"],
                description=tool.get("description", ""),
                input_schema=tool.get("inputSchema", {}),
            )
            for tool in result.get("tools", [])
        ]

    async def _call(self, method: str, params: Any) -> Dict[str, Any]:
        """发送 JSON-RPC 请求"""
        self.msg_id += 1
        msg_id = self.msg_id
        
        request = {
            "jsonrpc": "2.0",
            "id": msg_id,
            "method": method,
            "params": params,
        }
        
        # 创建 future
        future = asyncio.Future()
        self.pending[msg_id] = future
        
        # 发送请求
        data = json.dumps(request) + "\n"
        self.process.stdin.write(data.encode())
        await self.process.stdin.drain()
        
        # 等待响应
        try:
            result = await asyncio.wait_for(future, timeout=30.0)
            return result
        finally:
            self.pending.pop(msg_id, None)

    async def _read_loop(self) -> None:
        """读取响应"""
        while True:
            try:
                line = await self.process.stdout.readline()
                if not line:
                    break
                
                response = json.loads(line.decode())
                msg_id = response.get("id")
                
                if msg_id in self.pending:
                    future = self.pending[msg_id]
                    if "error" in response:
                        future.set_exception(Exception(response["error"]["message"]))
                    else:
                        future.set_result(response.get("result", {}))
            except Exception as e:
                logger.error(f"Error reading from MCP server {self.name}: {e}")
                break

    async def _read_stderr(self) -> None:
        """读取错误输出"""
        while True:
            try:
                line = await self.process.stderr.readline()
                if not line:
                    break
                logger.debug(f"[{self.name} stderr] {line.decode().strip()}")
            except Exception:
                break
