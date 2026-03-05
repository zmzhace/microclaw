"""命令执行工具"""

import asyncio
import shlex
from typing import Any, Dict

from loguru import logger

from src.tools.base import Tool


class ExecTool(Tool):
    """命令执行工具"""

    def __init__(self, timeout: int = 30, allow_dangerous: bool = False):
        self.timeout = timeout
        self.allow_dangerous = allow_dangerous
        
        # 危险命令黑名单
        self.dangerous_commands = {
            "rm", "rmdir", "del", "format", "mkfs",
            "dd", "fdisk", "parted", "shutdown", "reboot",
            "halt", "poweroff", "init", "systemctl",
        }

    @property
    def name(self) -> str:
        return "exec"

    @property
    def description(self) -> str:
        return "Execute a shell command"

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "command": {
                    "type": "string",
                    "description": "Shell command to execute",
                },
                "timeout": {
                    "type": "integer",
                    "description": f"Timeout in seconds (default: {self.timeout})",
                    "default": self.timeout,
                },
            },
            "required": ["command"],
        }

    async def execute(self, **kwargs) -> str:
        command = kwargs.get("command")
        timeout = kwargs.get("timeout", self.timeout)

        if not command:
            return "Error: command parameter is required"

        # 安全检查
        if not self.allow_dangerous:
            try:
                parts = shlex.split(command)
                cmd = parts[0] if parts else ""
                
                if cmd in self.dangerous_commands:
                    return f"Error: Dangerous command blocked: {cmd}"
            except Exception:
                pass  # 如果解析失败，继续执行

        try:
            # 执行命令
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=timeout,
                )
            except asyncio.TimeoutError:
                process.kill()
                await process.wait()
                return f"Error: Command timed out after {timeout} seconds"

            # 格式化输出
            result = []
            
            if stdout:
                result.append("STDOUT:")
                result.append(stdout.decode("utf-8", errors="replace"))
            
            if stderr:
                result.append("STDERR:")
                result.append(stderr.decode("utf-8", errors="replace"))
            
            if process.returncode != 0:
                result.append(f"\nExit code: {process.returncode}")
            
            return "\n".join(result) if result else "Command executed successfully (no output)"

        except Exception as e:
            logger.error(f"Exec error: {e}")
            return f"Error: Failed to execute command - {e}"
