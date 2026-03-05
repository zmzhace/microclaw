"""Memory工具"""

from pathlib import Path
from typing import Any, Dict

from src.tools.base import Tool


class UpdateMemoryTool(Tool):
    """更新Memory工具"""

    name = "update_memory"
    description = "Update the memory file with important information that should be remembered across conversations"

    def __init__(self, workspace: Path):
        self.workspace = workspace
        self.memory_file = workspace / "memory" / "MEMORY.md"

    def get_schema(self) -> Dict[str, Any]:
        """获取工具schema"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": {
                        "content": {
                            "type": "string",
                            "description": "The content to add to memory (will be appended)",
                        },
                        "section": {
                            "type": "string",
                            "description": "Optional section name to organize the memory",
                            "default": "General",
                        },
                    },
                    "required": ["content"],
                },
            },
        }

    async def execute(self, content: str, section: str = "General") -> str:
        """执行更新memory"""
        try:
            # 确保目录存在
            self.memory_file.parent.mkdir(parents=True, exist_ok=True)

            # 读取现有内容
            if self.memory_file.exists():
                existing_content = self.memory_file.read_text(encoding="utf-8")
            else:
                existing_content = "# Memory\n\nImportant information to remember:\n\n"

            # 添加新内容
            from datetime import datetime

            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
            new_entry = f"\n## {section} ({timestamp})\n\n{content}\n"

            updated_content = existing_content + new_entry

            # 写入文件
            self.memory_file.write_text(updated_content, encoding="utf-8")

            return f"Memory updated successfully in section '{section}'"

        except Exception as e:
            return f"Failed to update memory: {str(e)}"


class ReadMemoryTool(Tool):
    """读取Memory工具"""

    name = "read_memory"
    description = "Read the current memory file to recall important information"

    def __init__(self, workspace: Path):
        self.workspace = workspace
        self.memory_file = workspace / "memory" / "MEMORY.md"

    def get_schema(self) -> Dict[str, Any]:
        """获取工具schema"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": {},
                },
            },
        }

    async def execute(self) -> str:
        """执行读取memory"""
        try:
            if not self.memory_file.exists():
                return "Memory file does not exist yet. Use update_memory to create it."

            content = self.memory_file.read_text(encoding="utf-8")
            return content

        except Exception as e:
            return f"Failed to read memory: {str(e)}"
