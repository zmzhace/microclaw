# MicroClaw 轻量化完整平台开发路线图

## 设计原则

1. **轻量优先**: 保持 Python 的简洁性，避免过度设计
2. **渐进增强**: 从核心功能开始，逐步添加高级特性
3. **可选组件**: 高级功能作为可选模块，不影响核心
4. **最小依赖**: 尽量使用标准库和轻量级第三方库
5. **性能优化**: 关注启动速度和内存占用

## 目标架构

```
┌─────────────────────────────────────────────────────────────────┐
│                     Channel Adapters (轻量)                      │
│  基础: Telegram, WeChat Work, Webhook                           │
│  可选: Discord, Slack, 更多...                                   │
└──────────────────────────┬──────────────────────────────────────┘
                           │ Request + Context
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Orchestrator (新增)                           │
│  - Command Router (命令路由)                                     │
│  - Agent Router (Agent 路由)                                     │
│  - Event Bus (轻量事件总线)                                      │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Agent Runtime (增强)                          │
│  - Multi-Agent Support (多 Agent)                               │
│  - Session Manager (增强)                                        │
│  - Tool Policy (工具策略)                                        │
│  - Plugin System (插件系统)                                      │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Tools + Providers (扩展)                      │
│  - Enhanced Tools (增强工具)                                     │
│  - Memory with Search (语义记忆)                                │
│  - MCP Support (保持)                                            │
└─────────────────────────────────────────────────────────────────┘
```

## 开发阶段

### Phase 1: 核心增强 (Week 1-2) ✅ 开始

**目标**: 建立轻量化的多 Agent 基础

#### 1.1 Agent 抽象 (Day 1-2)
- [ ] 创建 `Agent` 类（轻量级）
  - agent_id, workspace, config
  - 独立的 session manager
  - 独立的 tool registry
- [ ] 实现 `AgentManager`
  - agent 注册和查找
  - agent 配置管理
  - 简单的内存存储（可选持久化）
- [ ] 修改 `Executor` 支持多 Agent
  - 接收 agent_id 参数
  - 路由到对应 agent

**文件**:
```
src/core/
├── agent.py          # Agent 类
├── agent_manager.py  # AgentManager
└── executor.py       # 修改支持多 Agent
```

#### 1.2 Orchestrator 层 (Day 3-4)
- [ ] 创建 `Orchestrator` 类
  - 命令路由（/status, /new, /reset, /agent）
  - Agent 路由（基于 session 或命令）
  - 简单的中间件机制
- [ ] 实现命令系统
  - 内置命令处理器
  - 可扩展的命令注册
- [ ] 集成到现有架构

**文件**:
```
src/core/
├── orchestrator.py   # Orchestrator 类
└── commands.py       # 命令系统
```

#### 1.3 轻量事件总线 (Day 5)
- [ ] 创建 `EventBus` 类
  - 简单的发布/订阅
  - 异步事件处理
  - 事件类型：lifecycle, tool, message
- [ ] 集成到 Executor 和 Orchestrator

**文件**:
```
src/core/
└── events.py         # EventBus
```

#### 1.4 Session 增强 (Day 6-7)
- [ ] 添加 JSONL 持久化（可选）
  - 配置开关（内存 vs 文件）
  - 异步写入
- [ ] 实现 session 策略
  - 基于时间的重置
  - 基于消息数的压缩
- [ ] 添加 session 元数据
  - 最后活跃时间
  - 消息统计
  - Agent 绑定

**文件**:
```
src/core/
├── session.py        # 增强 SessionManager
└── storage.py        # 存储抽象（内存/文件）
```

### Phase 2: 工具和策略 (Week 3-4)

#### 2.1 Tool Policy 系统 (Day 8-10)
- [ ] 创建 `ToolPolicy` 类
  - 工具分组（fs, runtime, web, admin）
  - 简单的权限检查
  - Agent 级别的策略
- [ ] 实现策略合并
  - 全局策略
  - Agent 策略
  - 运行时策略
- [ ] 集成到 Tool Registry

**文件**:
```
src/tools/
├── policy.py         # ToolPolicy
└── registry.py       # 修改支持策略
```

#### 2.2 增强工具 (Day 11-13)
- [ ] Agent 间通信工具
  - `agent_send`: 发送消息到其他 agent
  - `agent_list`: 列出可用 agents
  - `agent_spawn`: 创建临时 agent（可选）
- [ ] Session 管理工具
  - `session_list`: 列出 sessions
  - `session_history`: 获取历史
- [ ] 系统工具
  - `system_info`: 系统信息
  - `health_check`: 健康检查

**文件**:
```
src/tools/
├── agent_tools.py    # Agent 间通信
├── session_tools.py  # Session 管理
└── system_tools.py   # 系统工具
```

#### 2.3 语义记忆 (Day 14)
- [ ] 添加简单的语义搜索
  - 使用 sentence-transformers（轻量模型）
  - 或使用 OpenAI embeddings
  - 本地向量存储（numpy/faiss-lite）
- [ ] 实现 `memory_search` 工具
- [ ] 支持多文件记忆

**文件**:
```
src/tools/
└── memory.py         # 增强 memory 工具
src/core/
└── embeddings.py     # 可选的嵌入支持
```

### Phase 3: 插件系统 (Week 5)

#### 3.1 轻量插件系统 (Day 15-17)
- [ ] 定义插件接口
  - 生命周期钩子（简化版）
  - 工具注册
  - 命令注册
- [ ] 实现插件加载器
  - 从目录扫描
  - 动态导入
  - 依赖检查（可选）
- [ ] 内置插件示例
  - 日志插件
  - 统计插件

**文件**:
```
src/plugins/
├── base.py           # 插件基类
├── loader.py         # 插件加载器
├── hooks.py          # 钩子定义
└── builtin/          # 内置插件
    ├── logging.py
    └── stats.py
```

#### 3.2 插件钩子集成 (Day 18-19)
- [ ] 在 Orchestrator 中添加钩子点
- [ ] 在 Executor 中添加钩子点
- [ ] 在 Tool Registry 中添加钩子点
- [ ] 测试插件系统

### Phase 4: 渠道和基础设施 (Week 6-7)

#### 4.1 Channel Plugin 系统 (Day 20-22)
- [ ] 重构 Channel 接口
  - 统一的消息上下文
  - 支持 threading（可选）
  - 支持 mentions（可选）
- [ ] 实现 Channel Registry
- [ ] 添加更多渠道（可选）
  - WhatsApp（如果需要）
  - 更多...

**文件**:
```
src/channels/
├── base.py           # 增强 BaseChannel
├── registry.py       # Channel Registry
└── context.py        # 统一消息上下文
```

#### 4.2 轻量 Gateway (Day 23-25)
- [ ] 实现简单的 WebSocket 服务器
  - 使用 websockets 库
  - 基础的连接管理
  - 简单的认证
- [ ] 实现 Gateway API
  - agent 控制
  - session 管理
  - 事件订阅
- [ ] 可选的 Web UI（静态文件）

**文件**:
```
src/gateway/
├── server.py         # WebSocket 服务器
├── api.py            # Gateway API
└── auth.py           # 简单认证
static/               # 可选的 Web UI
└── index.html
```

#### 4.3 基础设施工具 (Day 26-28)
- [ ] 健康检查端点
- [ ] 简单的指标收集
- [ ] 日志改进
- [ ] 配置热重载（可选）

**文件**:
```
src/infra/
├── health.py         # 健康检查
├── metrics.py        # 指标收集
└── config_watcher.py # 配置监控
```

### Phase 5: 优化和完善 (Week 8)

#### 5.1 性能优化 (Day 29-30)
- [ ] 启动时间优化
  - 延迟导入
  - 并行初始化
- [ ] 内存优化
  - Session 清理
  - 缓存管理
- [ ] 响应速度优化
  - 连接池
  - 缓存策略

#### 5.2 测试和文档 (Day 31-35)
- [ ] 单元测试
- [ ] 集成测试
- [ ] 性能测试
- [ ] API 文档
- [ ] 使用指南
- [ ] 迁移指南

## 功能优先级

### 必须实现 (P0)
- ✅ Multi-Agent 支持
- ✅ Orchestrator 层
- ✅ 事件总线
- ✅ Session 持久化
- ✅ Tool Policy
- ✅ 插件系统（基础）

### 应该实现 (P1)
- ✅ Agent 间通信工具
- ✅ 命令系统
- ✅ 语义记忆
- ✅ Channel Registry
- ⚠️ 轻量 Gateway（简化版）

### 可以实现 (P2)
- ⚠️ Web UI
- ⚠️ 更多渠道
- ⚠️ 高级插件功能
- ⚠️ 分布式支持

## 轻量化策略

### 1. 可选依赖
```python
# 核心依赖（必须）
aiohttp
python-telegram-bot
openai
anthropic
pydantic
loguru
pyyaml

# 可选依赖
sentence-transformers  # 语义搜索
websockets            # Gateway
numpy                 # 向量存储
cryptography          # 加密（已有）
```

### 2. 配置驱动
```yaml
features:
  multi_agent: true          # 多 Agent
  session_persistence: true  # Session 持久化
  semantic_memory: false     # 语义记忆（可选）
  gateway: false             # Gateway（可选）
  plugins: true              # 插件系统
  
performance:
  lazy_import: true          # 延迟导入
  cache_system_prompt: true  # 缓存 system prompt
  max_sessions: 100          # 最大 session 数
```

### 3. 模块化设计
```
microclaw/
├── core/              # 核心（必须）
├── channels/          # 渠道（必须）
├── providers/         # 提供商（必须）
├── tools/             # 工具（必须）
├── plugins/           # 插件（可选）
├── gateway/           # Gateway（可选）
└── infra/             # 基础设施（可选）
```

### 4. 性能目标
- 启动时间: < 3s（核心功能）
- 内存占用: < 150MB（核心功能）
- 响应延迟: < 150ms（不含 LLM）
- 代码量: < 8,000 行（完整平台）

## 与 OpenClaw 的差异

| 功能 | OpenClaw | MicroClaw 轻量版 | 说明 |
|------|----------|-----------------|------|
| Agent Runtime | pi-agent-core | 内置 Agent 类 | 简化但完整 |
| Gateway | 完整 WS 服务 | 可选简化版 | 基础功能 |
| Plugin System | 完整钩子 | 简化钩子 | 核心功能 |
| Tool Policy | 多层策略 | 简化策略 | 实用为主 |
| Channel | 15+ 渠道 | 6-8 渠道 | 按需扩展 |
| Memory | 语义检索 | 可选语义 | 轻量实现 |
| UI | 完整 UI | 可选静态 UI | 简单为主 |
| 代码量 | ~50,000 行 | ~8,000 行 | 16% |

## 开发原则

1. **先实现，后优化**: 先保证功能完整，再优化性能
2. **测试驱动**: 每个功能都要有测试
3. **文档同步**: 代码和文档同步更新
4. **向后兼容**: 保持现有 API 兼容
5. **渐进式**: 可以分阶段部署和使用

## 成功标准

### 功能完整性
- ✅ 支持多 Agent 和 Agent 间通信
- ✅ 完整的命令系统
- ✅ 插件系统可用
- ✅ 工具策略生效
- ✅ Session 持久化工作
- ✅ 事件系统运行

### 性能指标
- ✅ 启动时间 < 3s
- ✅ 内存占用 < 150MB
- ✅ 响应延迟 < 150ms

### 代码质量
- ✅ 测试覆盖率 > 70%
- ✅ 文档完整
- ✅ 代码规范
- ✅ 类型注解

## 下一步行动

### 立即开始 (今天)
1. 创建 `Agent` 类和 `AgentManager`
2. 实现基础的多 Agent 支持
3. 修改 `Executor` 支持 agent_id

### 本周完成
1. 完成 Phase 1.1-1.2（Agent 抽象 + Orchestrator）
2. 编写测试
3. 更新文档

### 两周目标
1. 完成 Phase 1（核心增强）
2. 开始 Phase 2（工具和策略）

---

**创建时间**: 2026-03-05
**预计完成**: 2026-04-30 (8 周)
**当前状态**: 🚀 准备开始
