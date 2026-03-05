#!/usr/bin/env python3
"""MicroClaw 主入口"""

import asyncio
from pathlib import Path

from src.core.app import MicroClaw
from src.tools.exec import ExecTool
from src.tools.filesystem import ListDirectoryTool, ReadFileTool, WriteFileTool
from src.tools.web import DuckDuckGoSearchTool, WebFetchTool

# 可选导入渠道
try:
    from src.channels.telegram import TelegramChannel
except ImportError:
    TelegramChannel = None

try:
    from src.channels.discord import DiscordChannel
except ImportError:
    DiscordChannel = None

try:
    from src.channels.slack import SlackChannel
except ImportError:
    SlackChannel = None

from src.channels.wecom import WeComChannel
from src.channels.webhook import WebhookChannel


async def main():
    """主函数"""
    print("=" * 60)
    print("MicroClaw Starting...")
    print("=" * 60)
    
    # 加载配置
    config_path = Path("config.yaml")
    if not config_path.exists():
        config_path = Path("config.example.yaml")
    
    print(f"Loading config from: {config_path}")
    app = MicroClaw.from_config(config_path)
    
    # 注册工具
    print("\nRegistering tools...")
    workspace = app.config.core.workspace
    app.register_tool(ReadFileTool(workspace))
    app.register_tool(WriteFileTool(workspace))
    app.register_tool(ListDirectoryTool(workspace))
    app.register_tool(ExecTool(timeout=30))
    app.register_tool(DuckDuckGoSearchTool(max_results=5))
    app.register_tool(WebFetchTool())
    
    # Memory工具
    from src.tools.memory import UpdateMemoryTool, ReadMemoryTool
    app.register_tool(UpdateMemoryTool(workspace))
    app.register_tool(ReadMemoryTool(workspace))
    
    print(f"✓ Registered {len(app.executor.tools.get_schemas())} tools")
    
    # 注册渠道
    print("\nRegistering channels...")
    for name, config in app.config.channels.items():
        if not config.enabled:
            print(f"  - {name}: disabled")
            continue
        
        try:
            print(f"  - {name}: initializing...")
            if name == "telegram" and TelegramChannel:
                channel = TelegramChannel(name, config.settings, app.orchestrator)
            elif name == "discord" and DiscordChannel:
                channel = DiscordChannel(name, config.settings, app.orchestrator)
            elif name == "slack" and SlackChannel:
                channel = SlackChannel(name, config.settings, app.orchestrator)
            elif name == "wecom":
                channel = WeComChannel(name, config.settings, app.orchestrator)
            elif name == "webhook":
                channel = WebhookChannel(name, config.settings, app.orchestrator)
            else:
                print(f"    Channel {name} not available or unknown")
                continue
            
            app.register_channel(name, channel)
            print(f"    ✓ {name} registered")
        except Exception as e:
            print(f"    ✗ Failed to initialize channel {name}: {e}")
            import traceback
            traceback.print_exc()
    
    print(f"\n✓ Total channels registered: {len(app.channels)}")
    print("=" * 60)
    
    # 启动应用
    await app.start()


if __name__ == "__main__":
    print("Starting MicroClaw...")
    print(f"Python version: {__import__('sys').version}")
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nShutting down...")
    except Exception as e:
        print(f"Fatal error: {e}")
        import traceback
        traceback.print_exc()
