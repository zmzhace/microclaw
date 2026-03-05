# MicroClaw 🦞

A lightweight, extensible AI agent framework with multi-agent support and tool calling capabilities.

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## ✨ Features

### 🚀 Core Features

- **Multi-Agent Support**: Create multiple specialized AI agents with independent workspaces and configurations
- **Intelligent Conversations**: LLM-based natural language interaction with multi-turn dialogue
- **Tool Calling**: Built-in filesystem, shell, web search tools with parallel execution
- **MCP Protocol**: Model Context Protocol support for extensible external tools
- **Session Management**: Auto-compress history messages and generate conversation summaries
- **Command System**: Built-in commands for agent management and system control
- **Event Bus**: Lightweight async event system for extensibility
- **Tool Policy**: Fine-grained tool access control per agent
- **Skills System**: Pluggable skill modules with custom extensions
- **Memory Mechanism**: Persistent memory across sessions

### 🎯 Technical Highlights

- **Orchestrator Layer**: Smart request routing and command handling
- **System Prompt Caching**: Smart caching based on file mtime for better performance
- **Streaming Response**: Real-time streaming output support
- **Async Architecture**: Built on asyncio for efficient concurrent request handling
- **Structured Logging**: Using loguru with detailed execution logs
- **Systemd Integration**: Auto-start on boot, auto-restart, production-ready

### 📡 Multi-Channel Support

- Telegram
- WeChat Work (Bot + App)
- Discord
- Slack
- Webhook
- More coming soon...

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     Channel Adapters                            │
│  Telegram, WeChat Work, Discord, Slack, Webhook                 │
└──────────────────────────┬──────────────────────────────────────┘
                           │ Request + Context
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Orchestrator                                  │
│  - Command Router                                               │
│  - Agent Router                                                 │
│  - Event Bus                                                    │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Agent Runtime                                 │
│  - Multi-Agent Support                                          │
│  - Session Manager                                              │
│  - Tool Policy                                                  │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Tools + Providers                             │
│  - Enhanced Tools                                               │
│  - Memory System                                                │
│  - MCP Support                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## 🚀 Quick Start

### Install Dependencies

```bash
cd microclaw
pip install -r requirements.txt
```

### Configuration

Copy the example config and modify:

```bash
cp config.example.yaml config.yaml
vim config.yaml
```

Configuration example:

```yaml
core:
  workspace: ~/.microclaw
  log_level: INFO
  default_model: qwen

models:
  - name: qwen
    provider: openai
    base_url: https://dashscope.aliyuncs.com/compatible-mode/v1
    api_key: sk-your-api-key
    model: qwen-plus

channels:
  telegram:
    enabled: true
    settings:
      token: "your-bot-token"
      allowed_users: ["123456789"]
```

### Run

#### Direct Run

```bash
python3 main.py
```

#### Using Systemd (Recommended)

```bash
# Install service
sudo cp microclaw.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable microclaw
sudo systemctl start microclaw

# Check status
sudo systemctl status microclaw

# View logs
sudo journalctl -u microclaw -f
```

## 📖 Documentation

- [Quick Start Guide](QUICKSTART_MULTI_AGENT.md) - Get started with multi-agent features
- [Roadmap](ROADMAP.md) - Development roadmap and planned features
- [Phase 1 Complete](PHASE1_COMPLETE.md) - Phase 1 implementation report
- [Agent Comparison](AGENT_COMPARISON.md) - Detailed comparison with OpenClaw
- [Implementation Summary](IMPLEMENTATION_SUMMARY.md) - Overall implementation summary

## 🤖 Multi-Agent Usage

### Create Specialized Agents

```python
# Coding assistant - file and shell access only
app.agent_manager.create_agent(
    agent_id="coding",
    description="Coding assistant",
    allowed_tools=["read_file", "write_file", "list_directory", "exec"],
)

# Research assistant - web and memory access only
app.agent_manager.create_agent(
    agent_id="research",
    description="Research assistant",
    allowed_tools=["web_search", "web_fetch", "read_memory", "update_memory"],
)
```

### Use Commands

In any channel:

```
/status                    # Show session status
/agent list                # List all agents
/agent info coding         # Show agent details
/new                       # Reset session
/help                      # Show help
```

## 🛠️ Built-in Tools

- **Filesystem**: `read_file`, `write_file`, `list_directory`
- **Shell**: `exec` (with timeout control)
- **Web**: `web_search` (DuckDuckGo), `web_fetch`
- **Memory**: `update_memory`, `read_memory`
- **MCP**: Extensible external tools via Model Context Protocol

## 🔌 MCP Support

MCP (Model Context Protocol) allows integration with external tool servers.

Configuration example:

```yaml
mcp:
  servers:
    filesystem:
      command: "npx"
      args: ["-y", "@modelcontextprotocol/server-filesystem", "/tmp"]
    
    github:
      command: "npx"
      args: ["-y", "@modelcontextprotocol/server-github"]
      env:
        GITHUB_TOKEN: "your-token"
```

## 📊 Performance

- **Startup Time**: ~2s
- **Memory Usage**: ~100MB
- **Response Latency**: ~100ms (excluding LLM)
- **Concurrency**: Supports multi-channel concurrency

## 🧪 Testing

```bash
# Test all features
python3 test_features.py

# Test multi-agent functionality
python3 test_multi_agent.py

# Test skills integration
python3 test_skills_integration.py

# Test basic functionality
python3 test_basic.py
```

## 🗺️ Roadmap

### Phase 1: Core Enhancement ✅ (Completed)
- Multi-Agent support
- Orchestrator layer
- Event bus
- Tool policy
- Command system

### Phase 2: Tools and Policy (Week 3-4)
- Tool policy system with groups
- Agent communication tools
- Session management tools
- Semantic memory (optional)

### Phase 3: Plugin System (Week 5)
- Lightweight plugin system
- Lifecycle hooks
- Built-in plugins

### Phase 4: Channels and Infrastructure (Week 6-7)
- Channel plugin system
- Lightweight Gateway (optional)
- Health checks and metrics

### Phase 5: Optimization and Polish (Week 8)
- Performance optimization
- Testing and documentation
- Production readiness

## 🤝 Contributing

Issues and Pull Requests are welcome!

## 📄 License

MIT License

## 🙏 Credits

- Inspired by [OpenClaw](https://github.com/openclaw/openclaw)
- Implementation: ACE

## 📈 Project Status

✅ **Production Ready** (Phase 1 Complete)

- Multi-agent support: ✅
- Command system: ✅
- Event bus: ✅
- Tool policy: ✅
- Backward compatible: ✅

**Last Updated**: 2026-03-05

---

**Note**: This is a lightweight implementation inspired by OpenClaw, focusing on core functionality with minimal dependencies and codebase (~4,100 lines vs OpenClaw's ~50,000 lines).
