#!/usr/bin/env python3
"""基础功能测试"""

import asyncio
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from src.core.config import Config
from src.core.executor import Executor, Request
from src.tools.filesystem import ReadFileTool, WriteFileTool, ListDirectoryTool


async def test_config():
    """测试配置加载"""
    print("Testing config loading...")
    config = Config.from_yaml("config.yaml")
    print(f"✓ Loaded {len(config.models)} models")
    print(f"✓ Loaded {len(config.channels)} channels")
    print(f"✓ Default model: {config.default_model}")
    return config


async def test_executor(config):
    """测试执行器"""
    print("\nTesting executor...")
    executor = Executor(config)
    
    # 注册工具
    workspace = config.core.workspace
    executor.tools.register(ReadFileTool(workspace))
    executor.tools.register(WriteFileTool(workspace))
    executor.tools.register(ListDirectoryTool(workspace))
    
    print(f"✓ Registered {len(executor.tools.tools)} tools")
    print(f"✓ Initialized {len(executor.providers)} providers")
    
    return executor


async def test_simple_chat(executor):
    """测试简单对话"""
    print("\nTesting simple chat...")
    
    request = Request(
        session_id="test_session",
        user_id="test_user",
        channel="test",
        content="你好，请介绍一下你自己",
    )
    
    try:
        response = await executor.process(request)
        print(f"✓ Got response: {response.content[:100]}...")
        return True
    except Exception as e:
        print(f"✗ Error: {e}")
        return False


async def test_tool_call(executor):
    """测试工具调用"""
    print("\nTesting tool call...")
    
    request = Request(
        session_id="test_session_2",
        user_id="test_user",
        channel="test",
        content="请列出当前目录的文件",
    )
    
    try:
        response = await executor.process(request)
        print(f"✓ Got response with tool call: {response.content[:100]}...")
        return True
    except Exception as e:
        print(f"✗ Error: {e}")
        return False


async def main():
    """主测试函数"""
    print("=" * 60)
    print("MicroClaw Python Version - Basic Tests")
    print("=" * 60)
    
    try:
        # 测试配置
        config = await test_config()
        
        # 测试执行器
        executor = await test_executor(config)
        
        # 测试简单对话
        await test_simple_chat(executor)
        
        # 测试工具调用
        await test_tool_call(executor)
        
        # 清理
        await executor.close()
        
        print("\n" + "=" * 60)
        print("All tests completed!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
