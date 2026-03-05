"""会话管理"""

from collections import defaultdict
from typing import Any, Dict, List, Optional


class Message:
    """消息对象"""
    def __init__(
        self,
        content: str,
        role: str = "user",
        tool_calls: Optional[List[Dict[str, Any]]] = None,
        tool_results: Optional[List[Dict[str, Any]]] = None,
    ):
        self.content = content
        self.role = role
        self.tool_calls = tool_calls or []
        self.tool_results = tool_results or []


class Session:
    """会话对象"""

    def __init__(self, session_id: str):
        self.session_id = session_id
        self.messages: List[Message] = []
        self.max_messages = 100  # 最大消息数

    def add_message(self, message: Message) -> None:
        """添加消息"""
        self.messages.append(message)
        
        # 自动压缩（保留system message和最近的消息）
        if len(self.messages) > self.max_messages:
            self._compress_history()

    def _compress_history(self) -> None:
        """压缩历史消息（保留system message和最近50%的消息）"""
        if len(self.messages) <= 1:
            return
        
        from loguru import logger
        
        # 找到system message（通常是第一条）
        system_msg = None
        conversation = []
        
        for msg in self.messages:
            if msg.role == "system" and system_msg is None:
                system_msg = msg
            else:
                conversation.append(msg)
        
        if not conversation:
            return
        
        # 保留最近50%的对话
        keep_count = len(conversation) // 2
        if keep_count < 5:
            keep_count = min(5, len(conversation))
        
        dropped_count = len(conversation) - keep_count
        kept_conversation = conversation[-keep_count:]
        
        # 重建消息列表
        new_messages = []
        if system_msg:
            # 在system message中添加压缩提示
            compression_note = f"\n\n[Note: {dropped_count} older messages were compressed to save context. Recent conversation history is preserved below.]"
            compressed_system = Message(
                content=system_msg.content + compression_note,
                role="system"
            )
            new_messages.append(compressed_system)
        
        new_messages.extend(kept_conversation)
        self.messages = new_messages
        
        logger.info(f"[Session] Compressed history: dropped {dropped_count} messages, kept {keep_count}")

    def get_summary(self) -> str:
        """获取会话摘要（简单实现）"""
        if len(self.messages) <= 5:
            return ""
        
        # 提取最近几轮对话的关键信息
        recent_messages = self.messages[-10:]
        summary_parts = []
        
        for msg in recent_messages:
            if msg.role == "user":
                summary_parts.append(f"User: {msg.content[:100]}")
            elif msg.role == "assistant" and msg.content:
                summary_parts.append(f"Assistant: {msg.content[:100]}")
        
        return "\n".join(summary_parts[-5:])  # Last 5 rounds

    def get_messages(self) -> List[Dict]:
        """获取消息列表（转换为字典格式）"""
        result = []
        for msg in self.messages:
            if msg.role in ("user", "assistant") and msg.content:
                result.append({
                    "role": msg.role,
                    "content": msg.content,
                })
            if msg.tool_calls:
                # 添加助手的工具调用消息
                result.append({
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [
                        {
                            "id": tc["id"],
                            "type": "function",
                            "function": {
                                "name": tc["name"],
                                "arguments": tc["arguments"] if isinstance(tc["arguments"], str) else str(tc["arguments"]),
                            }
                        }
                        for tc in msg.tool_calls
                    ],
                })
            if msg.tool_results:
                # 添加工具结果消息
                for tool_result in msg.tool_results:
                    result.append({
                        "role": "tool",
                        "tool_call_id": tool_result["tool_call_id"],
                        "content": tool_result["content"],
                    })
        return result

    def clear(self) -> None:
        """清空会话"""
        self.messages.clear()


class SessionManager:
    """会话管理器"""

    def __init__(self):
        self.sessions: Dict[str, Session] = {}

    def get_or_create(self, session_id: str) -> Session:
        """获取或创建会话"""
        if session_id not in self.sessions:
            self.sessions[session_id] = Session(session_id)
        return self.sessions[session_id]

    def get(self, session_id: str) -> Session | None:
        """获取会话"""
        return self.sessions.get(session_id)

    def delete(self, session_id: str) -> None:
        """删除会话"""
        if session_id in self.sessions:
            del self.sessions[session_id]

    def clear_all(self) -> None:
        """清空所有会话"""
        self.sessions.clear()
