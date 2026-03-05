"""命令行接口"""

import asyncio
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

from microclaw import MicroClaw

console = Console()


@click.group()
@click.version_option(version="2.0.0")
def main():
    """MicroClaw - Ultra-lightweight AI assistant"""
    pass


@main.command()
@click.option(
    "--config",
    "-c",
    default="config.yaml",
    help="配置文件路径",
    type=click.Path(exists=True),
)
def start(config: str):
    """启动 MicroClaw"""
    console.print("[bold green]Starting MicroClaw...[/bold green]")
    
    try:
        app = MicroClaw.from_config(config)
        asyncio.run(app.start())
    except KeyboardInterrupt:
        console.print("\n[yellow]Stopped by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")
        raise


@main.command()
def init():
    """初始化配置文件"""
    config_path = Path("config.yaml")
    
    if config_path.exists():
        console.print("[yellow]config.yaml already exists[/yellow]")
        return
    
    # 创建示例配置
    example_config = """# MicroClaw 配置文件

core:
  workspace: ~/.microclaw
  log_level: INFO

models:
  - name: gpt4
    provider: openai
    model: gpt-4o
    api_key: sk-your-openai-key
    temperature: 0.7
    max_tokens: 4096

default_model: gpt4

channels:
  telegram:
    enabled: false
    settings:
      token: YOUR_BOT_TOKEN
      allowed_users:
        - 123456789

mcp:
  servers:
    filesystem:
      command: uvx
      args: [mcp-server-filesystem, /path/to/files]
      disabled: true
"""
    
    config_path.write_text(example_config)
    console.print(f"[green]Created {config_path}[/green]")
    console.print("Please edit the configuration file and add your API keys.")


@main.command()
@click.option(
    "--config",
    "-c",
    default="config.yaml",
    help="配置文件路径",
    type=click.Path(exists=True),
)
def info(config: str):
    """显示配置信息"""
    from src.core.config import Config
    
    cfg = Config.from_yaml(config)
    
    # 模型信息
    table = Table(title="Models")
    table.add_column("Name", style="cyan")
    table.add_column("Provider", style="magenta")
    table.add_column("Model", style="green")
    
    for model in cfg.models:
        table.add_row(model.name, model.provider, model.model)
    
    console.print(table)
    
    # 渠道信息
    table = Table(title="Channels")
    table.add_column("Name", style="cyan")
    table.add_column("Enabled", style="magenta")
    
    for name, channel in cfg.channels.items():
        enabled = "✓" if channel.enabled else "✗"
        table.add_row(name, enabled)
    
    console.print(table)
    
    # MCP 信息
    if cfg.mcp.servers:
        table = Table(title="MCP Servers")
        table.add_column("Name", style="cyan")
        table.add_column("Command", style="magenta")
        table.add_column("Status", style="green")
        
        for name, server in cfg.mcp.servers.items():
            status = "Disabled" if server.disabled else "Enabled"
            table.add_row(name, server.command, status)
        
        console.print(table)


if __name__ == "__main__":
    main()
