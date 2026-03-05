"""轻量级事件总线"""

import asyncio
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

from loguru import logger


class EventType(Enum):
    """事件类型"""
    # 生命周期事件
    AGENT_START = "agent.start"
    AGENT_END = "agent.end"
    AGENT_ERROR = "agent.error"
    
    # 工具事件
    TOOL_CALL = "tool.call"
    TOOL_RESULT = "tool.result"
    TOOL_ERROR = "tool.error"
    
    # 消息事件
    MESSAGE_RECEIVED = "message.received"
    MESSAGE_SENDING = "message.sending"
    MESSAGE_SENT = "message.sent"
    
    # Session 事件
    SESSION_CREATED = "session.created"
    SESSION_RESET = "session.reset"
    SESSION_COMPRESSED = "session.compressed"
    
    # 命令事件
    COMMAND_EXECUTED = "command.executed"


@dataclass
class Event:
    """事件"""
    type: EventType
    data: Dict[str, Any]
    source: Optional[str] = None
    timestamp: Optional[float] = None
    
    def __post_init__(self):
        if self.timestamp is None:
            import time
            self.timestamp = time.time()


EventHandler = Callable[[Event], Any]


class EventBus:
    """
    轻量级事件总线
    
    特性：
    - 异步事件处理
    - 支持多个订阅者
    - 简单的错误处理
    """
    
    def __init__(self):
        self.handlers: Dict[EventType, List[EventHandler]] = {}
        self._enabled = True
        
        logger.debug("EventBus initialized")
    
    def subscribe(self, event_type: EventType, handler: EventHandler):
        """
        订阅事件
        
        Args:
            event_type: 事件类型
            handler: 事件处理器（可以是同步或异步函数）
        """
        if event_type not in self.handlers:
            self.handlers[event_type] = []
        
        self.handlers[event_type].append(handler)
        logger.debug(f"Subscribed to {event_type.value}")
    
    def unsubscribe(self, event_type: EventType, handler: EventHandler):
        """取消订阅"""
        if event_type in self.handlers:
            try:
                self.handlers[event_type].remove(handler)
                logger.debug(f"Unsubscribed from {event_type.value}")
            except ValueError:
                pass
    
    async def publish(self, event: Event):
        """
        发布事件
        
        Args:
            event: 事件对象
        """
        if not self._enabled:
            return
        
        event_type = event.type
        
        if event_type not in self.handlers:
            return
        
        handlers = self.handlers[event_type]
        
        if not handlers:
            return
        
        logger.debug(f"Publishing event: {event_type.value} ({len(handlers)} handlers)")
        
        # 并发执行所有处理器
        tasks = []
        for handler in handlers:
            try:
                # 检查是否是异步函数
                if asyncio.iscoroutinefunction(handler):
                    tasks.append(handler(event))
                else:
                    # 同步函数，在 executor 中运行
                    loop = asyncio.get_event_loop()
                    tasks.append(loop.run_in_executor(None, handler, event))
            except Exception as e:
                logger.error(f"Error creating task for handler: {e}", exc_info=True)
        
        # 等待所有任务完成（忽略错误）
        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 记录错误
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    logger.error(
                        f"Event handler {i} failed for {event_type.value}: {result}",
                        exc_info=result
                    )
    
    def publish_sync(self, event: Event):
        """
        同步发布事件（创建任务但不等待）
        
        用于在同步代码中发布事件
        """
        if not self._enabled:
            return
        
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # 创建任务但不等待
                asyncio.create_task(self.publish(event))
            else:
                # 如果没有运行的 loop，直接运行
                loop.run_until_complete(self.publish(event))
        except Exception as e:
            logger.error(f"Error publishing event sync: {e}", exc_info=True)
    
    def enable(self):
        """启用事件总线"""
        self._enabled = True
        logger.info("EventBus enabled")
    
    def disable(self):
        """禁用事件总线"""
        self._enabled = False
        logger.info("EventBus disabled")
    
    def clear(self):
        """清除所有订阅"""
        self.handlers.clear()
        logger.info("EventBus cleared")
    
    def get_handler_count(self, event_type: Optional[EventType] = None) -> int:
        """获取处理器数量"""
        if event_type:
            return len(self.handlers.get(event_type, []))
        else:
            return sum(len(handlers) for handlers in self.handlers.values())


# 全局事件总线实例
_event_bus: Optional[EventBus] = None


def get_event_bus() -> EventBus:
    """获取全局事件总线"""
    global _event_bus
    if _event_bus is None:
        _event_bus = EventBus()
    return _event_bus


def reset_event_bus():
    """重置全局事件总线（主要用于测试）"""
    global _event_bus
    _event_bus = None


# 便捷函数
async def emit(event_type: EventType, data: Dict[str, Any], source: Optional[str] = None):
    """发布事件的便捷函数"""
    event = Event(type=event_type, data=data, source=source)
    await get_event_bus().publish(event)


def emit_sync(event_type: EventType, data: Dict[str, Any], source: Optional[str] = None):
    """同步发布事件的便捷函数"""
    event = Event(type=event_type, data=data, source=source)
    get_event_bus().publish_sync(event)


def on(event_type: EventType):
    """装饰器：订阅事件"""
    def decorator(func: EventHandler):
        get_event_bus().subscribe(event_type, func)
        return func
    return decorator
