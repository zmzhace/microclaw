"""工具基类"""

from abc import ABC, abstractmethod
from typing import Any, Dict


class Tool(ABC):
    """工具基类"""

    name: str
    description: str

    @abstractmethod
    async def execute(self, **kwargs: Any) -> Any:
        """执行工具"""
        pass

    def get_schema(self) -> Dict[str, Any]:
        """获取工具 schema"""
        # 子类可以重写此方法提供自定义 schema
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
