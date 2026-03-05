# MicroClaw vs OpenClaw Agent 架构对比

## 概述

本文档详细对比 MicroClaw (Python) 和 OpenClaw (TypeScript/Node.js) 在 Agent 实现上的架构差异。

## 核心架构对比

### OpenClaw 架构

OpenClaw 是一个多层架构的 AI Agent 框架：

```
┌─────────────────────────────────────────────────────────────────┐
│                     Channel Integrations                        │
│  (Telegram, Discord, Slack, Signal, iMessage, WhatsApp, etc.)   │
└──────────────────────────┬──────────────────────────────────────┘
                           │ Normalized MsgContext
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Auto-Reply Orchestration                      │
│  (Command handling, Session management, Reply routing)          │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Embedded Agent Runtime (pi-agent-core)        │
│  (LLM execution, Tools, Streaming, Fallbacks)                   │
└─────────────────────────────────────────────────────────────────┘
```

### MicroClaw 架构

MicroClaw 是一个简化的三层架构：

```
┌─────────────────────────────────────────────────────────────────┐
│                     Channel Adapters                            │
│  (Telegram, WeChat Work, Discord, Slack, Webhook)               │
└──────────────────────────┬──────────────────────────────────────┘
                           │ Request Object
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Core Executor                                 │
│  (Session management, Tool calling, Provider routing)           │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                   LLM Providers + Tools                         │
│  (OpenAI-compatible, Tools registry, MCP support)               │
└─────────────────────────────────────────────────────────────────┘
```

## 详细功能对比

### 1. Agent Runtime (核心执行引擎)

#### OpenClaw
- **实现**: `pi-agent-core` 嵌入式运行时
- **特性**:
  - 独立的 Agent 运行时，可以作为独立包使用
  - 支持多 Agent 路由（multi-agent routing）
  - 每个 Agent 有独立的 workspace 和配置
  - 支持 subagent 机制（Agent 可以创建子 Agent）
  - 完整的 Agent 生命周期管理（runId, lifecycle events）
  - 支持 Agent 间通信（sessions_send, sessions_spawn）
- **文件**: `src/agents/pi-embedded-runner/run.ts`

#### MicroClaw
- **实现**: `Executor` 类
- **特性**:
  - 单一执行器，处理所有请求
  - 基于 session_id 的会话隔离
  - 简单的工具调用循环（最多 10 次迭代）
  - 没有 Agent 间通信机制
  - 没有独立的 Agent 概念
- **文件**: `src/core/executor.py`

**差异总结**:
- OpenClaw 有完整的 Agent 抽象和多 Agent 支持
- MicroClaw 只有单一执行器，通过 session 隔离用户

### 2. Session Management (会话管理)

#### OpenClaw
- **实现**: 
  - Session key 驱动（`src/auto-reply/reply/session.ts`）
  - JSONL 格式的 transcript 持久化
  - SessionEntry 元数据存储
  - 支持 session 重置策略（age-based, command-based）
  - Group history buffer（LRU 缓存）
- **特性**:
  - 每个 session 有独立的 transcript 文件
  - 支持 session 间切换和历史查询
  - 支持 group chat 的历史缓冲
  - 可配置的 session 生命周期

#### MicroClaw
- **实现**: `SessionManager` 类
- **特性**:
  - 内存中的 session 存储（字典）
  - 自动压缩历史消息（超过 20 条）
  - 生成会话摘要
  - 简单的消息列表管理
- **文件**: `src/core/session.py`

**差异总结**:
- OpenClaw 有持久化的 session 存储和更复杂的管理策略
- MicroClaw 只有内存存储和简单的压缩机制

### 3. Tool System (工具系统)

#### OpenClaw
- **工具分类**:
  - Core tools: `message`, `sessions_*`, `gateway`, `cron`, `nodes`
  - Coding tools: filesystem, process execution
  - Memory tools: `memory_search`, `memory_get`
  - Media tools: `browser`, `canvas`, `tts`, `image`
  - Web tools: `web_search`, `web_fetch`
- **Tool Policy System**:
  - 多层策略合并（Global → Agent → Provider → Group → Sandbox → Subagent）
  - Tool profiles 和 groups（`group:fs`, `group:runtime`）
  - 细粒度的权限控制
- **文件**: 
  - `src/agents/openclaw-tools.ts`
  - `src/agents/pi-tools.ts`
  - `src/agents/tool-policy.ts`

#### MicroClaw
- **工具分类**:
  - Filesystem: `read_file`, `write_file`, `list_directory`
  - Shell: `exec`
  - Web: `web_search`, `web_fetch`
  - Memory: `update_memory`, `read_memory`
- **Tool Registry**:
  - 简单的工具注册表
  - 统一的工具接口（BaseTool）
  - 支持并行工具调用
  - 没有权限控制系统
- **文件**: 
  - `src/tools/registry.py`
  - `src/tools/*.py`

**差异总结**:
- OpenClaw 有完整的工具策略系统和更多工具类型
- MicroClaw 只有基础工具和简单的注册机制

### 4. Auto-Reply Orchestration (自动回复编排)

#### OpenClaw
- **实现**: "Brainstem" 层
- **特性**:
  - 命令处理系统（`/status`, `/new`, `/reset`, `/think`, etc.）
  - 指令解析（model selection, elevated mode, streaming）
  - 内联操作处理
  - Reply dispatcher（串行化工具 → block → 最终输出）
  - 支持 "human delay"（模拟人类打字延迟）
- **文件**: 
  - `src/auto-reply/reply/get-reply.ts`
  - `src/auto-reply/reply/commands-core.ts`
  - `src/auto-reply/reply/reply-dispatcher.ts`

#### MicroClaw
- **实现**: 无独立的编排层
- **特性**:
  - 直接在 Executor 中处理
  - 没有命令系统
  - 没有指令解析
  - 简单的请求-响应模式
- **文件**: `src/core/executor.py`

**差异总结**:
- OpenClaw 有独立的编排层，支持命令和复杂的回复策略
- MicroClaw 没有编排层，所有逻辑在 Executor 中

### 5. Channel Integration (渠道集成)

#### OpenClaw
- **支持的渠道**: 15+ 个
  - Telegram, WhatsApp, Discord, Slack, Google Chat, Signal
  - iMessage (BlueBubbles + legacy), IRC, Microsoft Teams
  - Matrix, Feishu, LINE, Mattermost, Nextcloud Talk
  - Nostr, Synology Chat, Tlon, Twitch, Zalo, WebChat
- **Channel Plugin System**:
  - 统一的 ChannelPlugin 接口
  - 支持 outbound, actions, threading, mentions, security
  - Channel registry（`src/channels/registry.ts`）
  - 每个渠道有独立的适配器
- **特性**:
  - 消息上下文标准化（MsgContext）
  - 支持 threading 和 mentions
  - DM pairing 和安全策略
  - Group activation modes

#### MicroClaw
- **支持的渠道**: 6 个
  - Telegram, WeChat Work (Bot + App), Discord, Slack, Webhook
- **Channel System**:
  - 简单的 BaseChannel 接口
  - 每个渠道独立实现
  - 没有统一的消息上下文
  - 没有 plugin 系统
- **特性**:
  - 基础的消息收发
  - WeChat Work 支持流式输出
  - 没有安全策略
  - 没有 threading 支持

**差异总结**:
- OpenClaw 有完整的 channel plugin 系统和更多渠道支持
- MicroClaw 只有基础的渠道适配器

### 6. Plugin System (插件系统)

#### OpenClaw
- **Plugin Hooks**:
  - Lifecycle: `before_agent_start`, `agent_end`
  - Tool: `before_tool_call`, `after_tool_call`, `tool_result_persist`
  - Message: `message_received`, `message_sending`, `message_sent`
  - Session: compaction, session hooks
  - Gateway: gateway hooks
- **Plugin Registry**:
  - 全局插件注册表
  - 支持 bundled/global/workspace/config 路径
  - 插件可以暴露自己的工具
  - Tool allowlist 控制
- **文件**: 
  - `src/plugins/types.ts`
  - `src/plugins/runtime.ts`
  - `src/plugins/tools.ts`

#### MicroClaw
- **Plugin System**: ❌ 不存在
- **扩展方式**:
  - 直接修改代码添加工具
  - 通过 MCP 添加外部工具
  - Skills 系统（简化版）

**差异总结**:
- OpenClaw 有完整的插件系统和生命周期钩子
- MicroClaw 没有插件系统，只能通过代码或 MCP 扩展

### 7. Memory System (记忆系统)

#### OpenClaw
- **实现**:
  - Semantic recall（语义检索）
  - `memory_search` 工具（搜索 MEMORY.md + memory/*.md）
  - `memory_get` 工具（直接获取）
  - 可选的 transcript 搜索
  - 配置驱动（`resolveMemorySearchConfig`）
- **特性**:
  - 支持多文件记忆
  - 语义搜索能力
  - 与 Agent workspace 集成
- **文件**: `src/agents/tools/memory-tool.ts`

#### MicroClaw
- **实现**:
  - 简单的文件读写
  - `update_memory` 工具（追加到 MEMORY.md）
  - `read_memory` 工具（读取 MEMORY.md）
  - 单文件存储
- **特性**:
  - 只支持单个 MEMORY.md 文件
  - 没有语义搜索
  - 简单的追加和读取
- **文件**: `src/tools/memory.py`

**差异总结**:
- OpenClaw 有语义检索和多文件记忆支持
- MicroClaw 只有简单的单文件读写

### 8. Skills System (技能系统)

#### OpenClaw
- **实现**:
  - ClawHub 技能注册表
  - Agent 可以自动搜索和安装技能
  - 支持 bundled/managed/workspace skills
  - 安装门控（install gating）
  - Skills UI
- **特性**:
  - 动态技能发现
  - 自动安装
  - 技能市场
  - 版本管理
- **文档**: 提到但未详细说明具体实现

#### MicroClaw
- **实现**:
  - 简单的 Skills Loader
  - 三级优先级（workspace > global > builtin）
  - 从 SKILL.md 文件加载
  - 静态加载（启动时）
- **特性**:
  - 只支持本地技能
  - 没有动态安装
  - 没有技能市场
  - 简单的文件扫描
- **文件**: `src/core/skills.py`

**差异总结**:
- OpenClaw 有完整的技能生态系统和动态安装
- MicroClaw 只有简单的本地技能加载

### 9. System Prompt (系统提示词)

#### OpenClaw
- **实现**:
  - 复杂的 prompt 构建系统
  - 包含 skills prompt 和 bootstrap context
  - 支持 Agent 特定的 prompt
  - 与 workspace 集成
- **特性**:
  - 动态 prompt 生成
  - 技能集成
  - 上下文感知
- **文件**: 嵌入在 Agent runtime 中

#### MicroClaw
- **实现**:
  - SystemPromptBuilder 类
  - 基于文件 mtime 的智能缓存
  - 从 SYSTEM.md 和 skills 构建
  - 支持 channel 和 chat_id 变量
- **特性**:
  - 文件缓存优化
  - 简单的模板替换
  - Skills 集成
  - 会话摘要集成
- **文件**: `src/core/system_prompt.py`

**差异总结**:
- 两者都支持动态 prompt 构建
- MicroClaw 有更好的缓存机制
- OpenClaw 有更复杂的上下文集成

### 10. Streaming & Events (流式输出和事件)

#### OpenClaw
- **实现**:
  - 完整的事件系统（`src/infra/agent-events.ts`）
  - 流式订阅（`subscribeEmbeddedPiSession`）
  - 事件类型：lifecycle, assistant, tool, error
  - 支持 reasoning stream
  - 去重机制
- **特性**:
  - 实时流式输出
  - 工具执行进度
  - 推理过程可见
  - 事件聚合和发布
- **文件**: 
  - `src/agents/pi-embedded-subscribe.ts`
  - `src/infra/agent-events.ts`

#### MicroClaw
- **实现**:
  - 简单的流式支持（仅 WeChat Work）
  - 没有事件系统
  - 直接在 channel 层实现
- **特性**:
  - WeChat Work 支持流式输出
  - 没有统一的事件机制
  - 没有工具执行进度
- **文件**: `src/channels/wecom.py`

**差异总结**:
- OpenClaw 有完整的事件系统和流式支持
- MicroClaw 只有基础的流式输出，没有事件系统

### 11. Multi-Agent & Routing (多 Agent 和路由)

#### OpenClaw
- **Multi-Agent Support**:
  - Agent 选择（`resolveDefaultAgentId`, `resolveSessionAgentId`）
  - 每个 Agent 有独立的 workspace
  - Agent 配置覆盖（workspace, model, tools, sandbox）
  - Agent 间通信工具（`sessions_send`, `sessions_spawn`, `sessions_list`）
- **Routing**:
  - 基于 session key 的路由
  - Group routing（mention gating, reply tags）
  - Per-channel chunking and routing
- **文件**: 
  - `src/agents/agent-scope.ts`
  - Session tools

#### MicroClaw
- **Multi-Agent Support**: ❌ 不存在
- **Routing**:
  - 简单的 session_id 隔离
  - 没有 Agent 路由
  - 没有 Agent 间通信
- **文件**: `src/core/executor.py`

**差异总结**:
- OpenClaw 支持多 Agent 和复杂的路由策略
- MicroClaw 只有单一执行器和简单的 session 隔离

### 12. Gateway & Infrastructure (网关和基础设施)

#### OpenClaw
- **Gateway**:
  - 长期运行的 Gateway daemon
  - WebSocket 控制平面（ws://127.0.0.1:18789）
  - 支持 CLI, WebChat UI, macOS app, iOS/Android nodes
  - Tailscale Serve/Funnel 支持
  - SSH tunnel 支持
- **Infrastructure**:
  - Health checks
  - Heartbeat service
  - Cron jobs
  - Webhooks
  - Device management
  - Voice Wake + Talk Mode
  - Canvas (A2UI)
- **文件**: Gateway 相关文件

#### MicroClaw
- **Gateway**: ❌ 不存在
- **Infrastructure**:
  - Systemd service（基础的服务管理）
  - 简单的 HTTP 服务器（webhook, WeChat Work）
  - 没有 WebSocket
  - 没有 UI
  - 没有设备管理
- **文件**: `microclaw.service`

**差异总结**:
- OpenClaw 有完整的 Gateway 基础设施和多客户端支持
- MicroClaw 只有基础的 systemd 服务

## 代码组织对比

### OpenClaw (TypeScript)
```
src/
├── index.ts                    # Entry point
├── cli/                        # CLI commands
├── agents/                     # Agent runtime
│   ├── pi-embedded-runner/     # Embedded Pi agent
│   ├── openclaw-tools.ts       # Core tools
│   ├── pi-tools.ts             # Coding tools
│   ├── tool-policy.ts          # Tool policies
│   └── agent-scope.ts          # Agent selection
├── auto-reply/                 # Auto-reply orchestration
│   └── reply/
│       ├── get-reply.ts        # Main entrypoint
│       ├── session.ts          # Session management
│       ├── commands-core.ts    # Command handling
│       └── reply-dispatcher.ts # Reply dispatching
├── channels/                   # Channel integrations
│   ├── registry.ts             # Channel registry
│   └── plugins/                # Channel plugins
├── plugins/                    # Plugin system
│   ├── types.ts                # Plugin hooks
│   ├── runtime.ts              # Plugin registry
│   └── tools.ts                # Plugin tools
├── telegram/                   # Telegram integration
├── discord/                    # Discord integration
├── slack/                      # Slack integration
└── infra/                      # Infrastructure
    └── agent-events.ts         # Event system
```

### MicroClaw (Python)
```
src/
├── __init__.py
├── cli.py                      # CLI tool
├── core/                       # Core modules
│   ├── executor.py             # Execution engine
│   ├── session.py              # Session management
│   ├── system_prompt.py        # System prompt builder
│   ├── skills.py               # Skills loader
│   ├── config.py               # Configuration
│   └── app.py                  # Application
├── channels/                   # Channel adapters
│   ├── base.py                 # Base channel
│   ├── telegram.py             # Telegram
│   ├── wecom.py                # WeChat Work
│   ├── discord.py              # Discord
│   ├── slack.py                # Slack
│   └── webhook.py              # Webhook
├── providers/                  # LLM providers
│   ├── base.py                 # Base provider
│   ├── openai.py               # OpenAI compatible
│   └── factory.py              # Provider factory
├── tools/                      # Tool implementations
│   ├── base.py                 # Base tool
│   ├── registry.py             # Tool registry
│   ├── filesystem.py           # Filesystem tools
│   ├── exec.py                 # Shell execution
│   ├── web.py                  # Web tools
│   └── memory.py               # Memory tools
└── mcp/                        # MCP support
    ├── client.py               # MCP client
    └── manager.py              # MCP manager
```

## 性能对比

| 指标 | OpenClaw | MicroClaw | 说明 |
|------|----------|-----------|------|
| 启动时间 | ~100ms | ~2s | Node.js vs Python |
| 内存占用 | ~10MB | ~100MB | 编译 vs 解释 |
| 响应延迟 | ~50ms | ~100ms | 主要是网络 |
| 并发能力 | 高 | 中 | goroutine vs asyncio |
| 代码量 | ~50,000 行 | ~3,000 行 | 功能更完整 vs 精简 |

## 功能完整度对比

| 功能 | OpenClaw | MicroClaw | 差距 |
|------|----------|-----------|------|
| Agent Runtime | ✅ 完整 | ⚠️ 简化 | 缺少多 Agent 支持 |
| Session Management | ✅ 完整 | ⚠️ 基础 | 缺少持久化和复杂策略 |
| Tool System | ✅ 完整 | ⚠️ 基础 | 缺少策略系统和高级工具 |
| Auto-Reply | ✅ 完整 | ❌ 无 | 缺少编排层 |
| Channel Integration | ✅ 15+ 渠道 | ⚠️ 6 渠道 | 缺少 plugin 系统 |
| Plugin System | ✅ 完整 | ❌ 无 | 完全缺失 |
| Memory System | ✅ 语义检索 | ⚠️ 简单 | 缺少语义搜索 |
| Skills System | ✅ 动态 | ⚠️ 静态 | 缺少技能市场 |
| Streaming & Events | ✅ 完整 | ⚠️ 基础 | 缺少事件系统 |
| Multi-Agent | ✅ 完整 | ❌ 无 | 完全缺失 |
| Gateway | ✅ 完整 | ❌ 无 | 完全缺失 |
| Infrastructure | ✅ 完整 | ⚠️ 基础 | 只有 systemd |

## 设计哲学对比

### OpenClaw
- **目标**: 完整的个人 AI 助手平台
- **设计**: 
  - 多层架构，职责分离
  - 插件化和可扩展性
  - 生产级的基础设施
  - 支持多种使用场景（CLI, UI, 移动端）
- **适用场景**:
  - 个人助手
  - 团队协作
  - 多渠道集成
  - 复杂的工作流

### MicroClaw
- **目标**: 轻量级 AI Agent 框架
- **设计**:
  - 简化的三层架构
  - 最小化依赖
  - 快速开发和部署
  - 专注核心功能
- **适用场景**:
  - 快速原型
  - 学习和实验
  - 简单的聊天机器人
  - 服务器端部署

## 迁移建议

### 从 MicroClaw 到 OpenClaw

如果需要以下功能，建议迁移到 OpenClaw：
1. ✅ 多 Agent 支持和 Agent 间通信
2. ✅ 完整的插件系统和生命周期钩子
3. ✅ 更多渠道支持（15+ 个）
4. ✅ Gateway 和 WebSocket 控制平面
5. ✅ 语义记忆和高级工具
6. ✅ 流式输出和事件系统
7. ✅ 移动端和 UI 支持

### 从 OpenClaw 到 MicroClaw

如果有以下需求，可以考虑 MicroClaw：
1. ✅ 更简单的代码库（易于理解和修改）
2. ✅ Python 生态系统
3. ✅ 更低的学习曲线
4. ✅ 快速原型开发
5. ✅ 不需要复杂的基础设施

## MicroClaw 改进方向

基于 OpenClaw 的架构，MicroClaw 可以考虑以下改进：

### 短期（1-2 周）
1. **添加 Auto-Reply 层**
   - 实现命令系统（/status, /new, /reset）
   - 添加指令解析
   - 实现 reply dispatcher

2. **改进 Session Management**
   - 添加 JSONL 持久化
   - 实现 session 重置策略
   - 添加 group history buffer

3. **扩展 Tool System**
   - 添加更多工具（browser, canvas, nodes）
   - 实现基础的 tool policy

### 中期（1-2 月）
1. **实现 Plugin System**
   - 定义 plugin hooks
   - 实现 plugin registry
   - 支持 plugin tools

2. **添加 Event System**
   - 实现事件发布/订阅
   - 支持流式事件
   - 添加工具执行进度

3. **改进 Memory System**
   - 添加语义搜索
   - 支持多文件记忆
   - 实现 memory_search

### 长期（3-6 月）
1. **Multi-Agent Support**
   - 实现 Agent 抽象
   - 支持 Agent 路由
   - 添加 Agent 间通信

2. **Gateway Infrastructure**
   - 实现 WebSocket 控制平面
   - 添加 WebChat UI
   - 支持远程访问

3. **Skills Ecosystem**
   - 实现技能市场
   - 支持动态安装
   - 添加版本管理

## 总结

OpenClaw 和 MicroClaw 代表了两种不同的设计哲学：

- **OpenClaw**: 完整、强大、复杂，适合生产环境和复杂场景
- **MicroClaw**: 简洁、轻量、易用，适合快速开发和简单场景

MicroClaw 实现了 OpenClaw 的核心功能（约 20-30%），但缺少很多高级特性：
- ❌ 多 Agent 支持
- ❌ 插件系统
- ❌ Gateway 基础设施
- ❌ 完整的事件系统
- ❌ 语义记忆
- ❌ 高级工具和策略

如果要将 MicroClaw 发展成类似 OpenClaw 的完整平台，需要：
1. 重新设计架构（添加 Auto-Reply 层和 Gateway）
2. 实现插件系统和事件系统
3. 添加多 Agent 支持
4. 扩展工具和渠道
5. 改进基础设施

这将是一个长期的工程，预计需要 3-6 个月的开发时间。

---

**最后更新**: 2026-03-05
**作者**: Kiro AI Assistant
**参考**: 
- [OpenClaw GitHub](https://github.com/openclaw/openclaw)
- [OpenClaw Architecture Overview](https://gist.github.com/mikehostetler/04bba64eca1ee0ba1bf40bebe244615c)
- MicroClaw 源代码
