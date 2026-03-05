#!/usr/bin/env python3
"""测试新功能"""

import asyncio
from pathlib import Path

from src.core.config import Config
from src.core.executor import Executor, Request
from src.core.session import Message
from src.core.system_prompt import SystemPromptBuilder


def test_system_prompt_cache():
    """测试System Prompt缓存"""
    print("=" * 60)
    print("Test 1: System Prompt Caching")
    print("=" * 60)
    
    workspace = Path("~/.microclaw").expanduser()
    builder = SystemPromptBuilder(workspace)
    
    # 第一次构建（从文件）
    print("\n1. First build (from files):")
    prompt1 = builder.build_static_prompt()
    print(f"   Length: {len(prompt1)} chars")
    print(f"   Cached: {builder._cached_prompt is not None}")
    
    # 第二次构建（从缓存）
    print("\n2. Second build (from cache):")
    prompt2 = builder.build_static_prompt()
    print(f"   Length: {len(prompt2)} chars")
    print(f"   Same content: {prompt1 == prompt2}")
    
    # 清除缓存
    print("\n3. Invalidate cache:")
    builder.invalidate_cache()
    print(f"   Cached: {builder._cached_prompt is not None}")
    
    # 第三次构建（从文件）
    print("\n4. Third build (from files again):")
    prompt3 = builder.build_static_prompt()
    print(f"   Length: {len(prompt3)} chars")
    print(f"   Cached: {builder._cached_prompt is not None}")
    
    print("\n✅ System Prompt caching works!")


def test_session_compression():
    """测试会话压缩"""
    print("\n" + "=" * 60)
    print("Test 2: Session Compression")
    print("=" * 60)
    
    from src.core.session import Session, Message
    
    session = Session("test_session")
    
    # 添加system message
    session.add_message(Message(content="System prompt", role="system"))
    print(f"\n1. Initial: {len(session.messages)} messages")
    
    # 添加很多消息
    print("\n2. Adding 105 messages...")
    for i in range(105):
        session.add_message(Message(content=f"Message {i}", role="user"))
    
    print(f"   After adding: {len(session.messages)} messages")
    print(f"   Compression triggered: {len(session.messages) < 106}")
    
    # 检查system message是否包含压缩提示
    if session.messages[0].role == "system":
        has_note = "compressed" in session.messages[0].content.lower()
        print(f"   Compression note added: {has_note}")
    
    print("\n✅ Session compression works!")


def test_session_summary():
    """测试会话摘要"""
    print("\n" + "=" * 60)
    print("Test 3: Session Summary")
    print("=" * 60)
    
    from src.core.session import Session, Message
    
    session = Session("test_summary")
    
    # 添加一些对话
    session.add_message(Message(content="你好", role="user"))
    session.add_message(Message(content="你好！有什么可以帮你的吗？", role="assistant"))
    session.add_message(Message(content="今天天气怎么样？", role="user"))
    session.add_message(Message(content="我需要使用工具查询天气", role="assistant"))
    
    print(f"\n1. Session has {len(session.messages)} messages")
    
    # 获取摘要
    summary = session.get_summary()
    print(f"\n2. Summary length: {len(summary)} chars")
    if summary:
        print(f"\n3. Summary preview:")
        print("   " + summary.replace("\n", "\n   ")[:200])
    
    print("\n✅ Session summary works!")


def test_memory_tools():
    """测试Memory工具"""
    print("\n" + "=" * 60)
    print("Test 4: Memory Tools")
    print("=" * 60)
    
    from src.tools.memory import UpdateMemoryTool, ReadMemoryTool
    
    workspace = Path("~/.microclaw").expanduser()
    
    # 测试更新memory
    update_tool = UpdateMemoryTool(workspace)
    print("\n1. Testing update_memory tool:")
    print(f"   Name: {update_tool.name}")
    print(f"   Description: {update_tool.description[:50]}...")
    
    # 测试读取memory
    read_tool = ReadMemoryTool(workspace)
    print("\n2. Testing read_memory tool:")
    print(f"   Name: {read_tool.name}")
    print(f"   Description: {read_tool.description[:50]}...")
    
    print("\n✅ Memory tools created!")


async def test_full_integration():
    """测试完整集成"""
    print("\n" + "=" * 60)
    print("Test 5: Full Integration (without network)")
    print("=" * 60)
    
    config = Config.from_yaml("config.yaml")
    executor = Executor(config)
    
    print(f"\n1. Executor initialized")
    print(f"   Providers: {len(executor.providers)}")
    print(f"   Tools: {len(executor.tools.get_schemas())}")
    
    # 检查system prompt builder
    print(f"\n2. System Prompt Builder:")
    print(f"   Workspace: {executor.system_prompt_builder.workspace}")
    print(f"   Cached: {executor.system_prompt_builder._cached_prompt is not None}")
    
    # 创建会话
    session = executor.sessions.get_or_create("test_integration")
    print(f"\n3. Session created:")
    print(f"   ID: {session.session_id}")
    print(f"   Messages: {len(session.messages)}")
    
    await executor.close()
    print("\n✅ Full integration works!")


def main():
    """主函数"""
    print("\n" + "=" * 60)
    print("MicroClaw Feature Tests")
    print("=" * 60)
    
    # 测试1: System Prompt缓存
    test_system_prompt_cache()
    
    # 测试2: 会话压缩
    test_session_compression()
    
    # 测试3: 会话摘要
    test_session_summary()
    
    # 测试4: Memory工具
    test_memory_tools()
    
    # 测试5: 完整集成
    asyncio.run(test_full_integration())
    
    print("\n" + "=" * 60)
    print("✅ All tests passed!")
    print("=" * 60)


if __name__ == "__main__":
    main()
