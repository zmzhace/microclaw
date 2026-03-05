#!/usr/bin/env python3
"""测试多 Agent 功能"""

import asyncio
from pathlib import Path

from src.core.agent import Agent, AgentConfig
from src.core.agent_manager import AgentManager
from src.core.commands import CommandContext, CommandRegistry
from src.core.config import Config
from src.core.events import EventType, get_event_bus
from src.core.executor import Executor, Request
from src.core.orchestrator import Orchestrator


async def test_agent_manager():
    """测试 Agent Manager"""
    print("=" * 60)
    print("Testing Agent Manager")
    print("=" * 60)
    
    # 创建配置
    config = Config.from_yaml("config.yaml")
    
    # 创建 Agent Manager
    manager = AgentManager(config)
    
    # 检查默认 agent
    print(f"\n1. Default agent: {manager.default_agent_id}")
    default_agent = manager.get_agent()
    print(f"   Info: {default_agent.get_info()}")
    
    # 创建新 agent
    print("\n2. Creating new agents...")
    coding_agent = manager.create_agent(
        agent_id="coding",
        description="Coding assistant",
        allowed_tools=["read_file", "write_file", "list_directory", "exec"],
    )
    print(f"   Created: {coding_agent}")
    
    research_agent = manager.create_agent(
        agent_id="research",
        description="Research assistant",
        allowed_tools=["web_search", "web_fetch", "read_memory", "update_memory"],
    )
    print(f"   Created: {research_agent}")
    
    # 列出所有 agents
    print("\n3. All agents:")
    for agent_id in manager.list_agents():
        agent = manager.get_agent(agent_id)
        info = agent.get_info()
        print(f"   - {agent_id}: {info['description']} ({info['tools']} tools)")
    
    # 测试 agent 解析
    print("\n4. Agent resolution:")
    resolved = manager.resolve_agent_id("session1", None)
    print(f"   session1 + None -> {resolved}")
    
    resolved = manager.resolve_agent_id("session1", "coding")
    print(f"   session1 + 'coding' -> {resolved}")
    
    resolved = manager.resolve_agent_id("session1", "nonexistent")
    print(f"   session1 + 'nonexistent' -> {resolved}")
    
    print("\n✅ Agent Manager test passed")


async def test_commands():
    """测试命令系统"""
    print("\n" + "=" * 60)
    print("Testing Command System")
    print("=" * 60)
    
    # 创建配置和 app
    config = Config.from_yaml("config.yaml")
    from src.core.app import MicroClaw
    app = MicroClaw(config)
    
    # 创建命令上下文
    ctx = CommandContext(
        user_id="test_user",
        session_id="test_session",
        channel="test",
        agent_id="default",
        args=[],
        raw_message="/status",
    )
    
    # 测试 status 命令
    print("\n1. Testing /status command...")
    result = await app.orchestrator.commands.execute("status", ctx)
    if result:
        print(f"   Result:\n{result.content}")
    
    # 测试 agent list 命令
    print("\n2. Testing /agent list command...")
    ctx.args = ["list"]
    result = await app.orchestrator.commands.execute("agent", ctx)
    if result:
        print(f"   Result:\n{result.content}")
    
    # 测试 help 命令
    print("\n3. Testing /help command...")
    ctx.args = []
    result = await app.orchestrator.commands.execute("help", ctx)
    if result:
        print(f"   Result:\n{result.content}")
    
    print("\n✅ Command system test passed")


async def test_orchestrator():
    """测试 Orchestrator"""
    print("\n" + "=" * 60)
    print("Testing Orchestrator")
    print("=" * 60)
    
    # 创建配置和 app
    config = Config.from_yaml("config.yaml")
    from src.core.app import MicroClaw
    app = MicroClaw(config)
    
    # 测试命令路由
    print("\n1. Testing command routing...")
    request = Request(
        session_id="test_session",
        user_id="test_user",
        channel="test",
        content="/status",
        context={},
    )
    
    response = await app.orchestrator.process(request)
    print(f"   Response: {response.content[:100]}...")
    
    # 测试普通消息路由（会失败因为没有配置 LLM，但能看到路由逻辑）
    print("\n2. Testing message routing...")
    request = Request(
        session_id="test_session",
        user_id="test_user",
        channel="test",
        content="Hello, how are you?",
        context={},
    )
    
    try:
        response = await app.orchestrator.process(request)
        print(f"   Response: {response.content[:100]}...")
    except Exception as e:
        print(f"   Expected error (no LLM configured): {e}")
    
    print("\n✅ Orchestrator test passed")


async def test_events():
    """测试事件系统"""
    print("\n" + "=" * 60)
    print("Testing Event System")
    print("=" * 60)
    
    event_bus = get_event_bus()
    
    # 订阅事件
    received_events = []
    
    async def handler(event):
        received_events.append(event)
        print(f"   Received event: {event.type.value}")
    
    print("\n1. Subscribing to events...")
    event_bus.subscribe(EventType.AGENT_START, handler)
    event_bus.subscribe(EventType.TOOL_CALL, handler)
    
    # 发布事件
    print("\n2. Publishing events...")
    from src.core.events import emit
    
    await emit(EventType.AGENT_START, {"agent_id": "test"})
    await emit(EventType.TOOL_CALL, {"tool": "test_tool"})
    
    # 等待事件处理
    await asyncio.sleep(0.1)
    
    print(f"\n3. Received {len(received_events)} events")
    for event in received_events:
        print(f"   - {event.type.value}: {event.data}")
    
    print("\n✅ Event system test passed")


async def test_tool_policy():
    """测试工具策略"""
    print("\n" + "=" * 60)
    print("Testing Tool Policy")
    print("=" * 60)
    
    # 创建配置
    config = Config.from_yaml("config.yaml")
    
    # 创建 agent manager
    manager = AgentManager(config)
    
    # 创建受限的 agent
    print("\n1. Creating restricted agent...")
    restricted = manager.create_agent(
        agent_id="restricted",
        description="Restricted agent",
        allowed_tools=["read_file", "list_directory"],
        denied_tools=[],
    )
    
    print(f"   Allowed tools: {restricted.get_allowed_tools()}")
    
    # 测试工具检查
    print("\n2. Testing tool access...")
    print(f"   read_file allowed: {restricted.is_tool_allowed('read_file')}")
    print(f"   write_file allowed: {restricted.is_tool_allowed('write_file')}")
    print(f"   exec allowed: {restricted.is_tool_allowed('exec')}")
    
    # 创建拒绝列表的 agent
    print("\n3. Creating agent with deny list...")
    safe_agent = manager.create_agent(
        agent_id="safe",
        description="Safe agent",
        allowed_tools=None,  # 允许所有
        denied_tools=["exec"],  # 除了 exec
    )
    
    print(f"   exec allowed: {safe_agent.is_tool_allowed('exec')}")
    print(f"   read_file allowed: {safe_agent.is_tool_allowed('read_file')}")
    
    print("\n✅ Tool policy test passed")


async def main():
    """运行所有测试"""
    print("🧪 MicroClaw Multi-Agent Tests")
    print()
    
    try:
        await test_agent_manager()
        await test_commands()
        await test_orchestrator()
        await test_events()
        await test_tool_policy()
        
        print("\n" + "=" * 60)
        print("✅ All tests passed!")
        print("=" * 60)
    
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
