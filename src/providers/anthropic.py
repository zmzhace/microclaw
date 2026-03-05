"""Anthropic Claude 提供商"""

from typing import Any, Dict, List, Optional

import anthropic
from loguru import logger

from src.providers.base import BaseProvider


class AnthropicProvider(BaseProvider):
    """Anthropic Claude 提供商"""

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.client = anthropic.AsyncAnthropic(
            api_key=config.get("api_key"),
            base_url=config.get("api_base"),
        )
        self.model = config.get("model", "claude-sonnet-4")
        self.temperature = config.get("temperature", 0.7)
        self.max_tokens = config.get("max_tokens", 4096)

    async def chat(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """发送聊天请求"""
        try:
            # 转换消息格式
            claude_messages = self._convert_messages(messages)
            
            # 构建请求参数
            kwargs = {
                "model": self.model,
                "messages": claude_messages,
                "temperature": self.temperature,
                "max_tokens": self.max_tokens,
            }
            
            # 添加工具
            if tools:
                kwargs["tools"] = self._convert_tools(tools)
            
            # 调用 API
            response = await self.client.messages.create(**kwargs)
            
            # 解析响应
            result = {"content": ""}
            
            for block in response.content:
                if block.type == "text":
                    result["content"] += block.text
                elif block.type == "tool_use":
                    if "tool_calls" not in result:
                        result["tool_calls"] = []
                    result["tool_calls"].append({
                        "id": block.id,
                        "name": block.name,
                        "arguments": block.input,
                    })
            
            return result
            
        except Exception as e:
            logger.error(f"Anthropic API error: {e}")
            raise

    def _convert_messages(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """转换消息格式"""
        result = []
        for msg in messages:
            role = msg.get("role")
            
            if role == "user":
                result.append({
                    "role": "user",
                    "content": msg.get("content", ""),
                })
            elif role == "assistant":
                content = []
                if msg.get("content"):
                    content.append({"type": "text", "text": msg["content"]})
                if msg.get("tool_calls"):
                    for tool_call in msg["tool_calls"]:
                        content.append({
                            "type": "tool_use",
                            "id": tool_call["id"],
                            "name": tool_call["name"],
                            "input": tool_call["arguments"],
                        })
                result.append({"role": "assistant", "content": content})
            elif role == "tool":
                result.append({
                    "role": "user",
                    "content": [{
                        "type": "tool_result",
                        "tool_use_id": msg.get("tool_call_id"),
                        "content": msg.get("content", ""),
                    }],
                })
        
        return result

    def _convert_tools(self, tools: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """转换工具格式"""
        result = []
        for tool in tools:
            func = tool.get("function", {})
            result.append({
                "name": func.get("name"),
                "description": func.get("description"),
                "input_schema": func.get("parameters", {}),
            })
        return result

    async def close(self) -> None:
        """关闭客户端"""
        await self.client.close()
