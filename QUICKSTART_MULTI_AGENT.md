# MicroClaw 多 Agent 快速开始

## 简介

MicroClaw 现在支持多 Agent 架构！你可以创建多个专门的 AI 助手，每个都有自己的工作空间、工具权限和配置。

## 核心概念

### Agent
- 每个 Agent 是一个独立的 AI 助手
- 有自己的 workspace、sessions 和 tools
- 可以配置允许/拒绝的工具
- 可以使用不同的 LLM 模型

### Orchestrator
- 负责路由请求到正确的 Agent
- 处理命令（/status, /agent, /help 等）
- 管理 Agent 切换

### 命令系统
- 以 `/` 开头的消息会被识别为命令
- 内置多个管理命令
- 可以扩展自定义命令

## 快速开始

### 1. 基础使用（无需修改代码）

启动 MicroClaw 后，默认会创建一个 `default` Agent。

在任何渠道中发送：

```
/help                      # 查看所有命令
/status                    # 查看当前状态
/agent list                # 列出所有 agents
```

### 2. 创建专门的 Agent

修改 `main.py`，在启动前添加：

```python
async def main():
    # ... 现有代码 ...
    
    # 创建专门的 Agent
    print("\nCreating specialized agents...")
    
    # 编程助手 - 只能访问文件和执行命令
    app.agent_manager.create_agent(
        agent_id="coding",
        description="Coding assistant with file and shell access",
        allowed_tools=["read_file", "write_file", "list_directory", "exec"],
    )
    
    # 研究助手 - 只能搜索和记忆
    app.agent_manager.create_agent(
        agent_id="research",
        description="Research assistant with web and memory access",
        allowed_tools=["web_search", "web_fetch", "read_memory", "update_memory"],
    )
    
    # 安全助手 - 可以访问所有工具，除了 exec
    app.agent_manager.create_agent(
        agent_id="safe",
        description="Safe assistant without shell access",
        allowed_tools=None,  # 允许所有
        denied_tools=["exec"],  # 除了 exec
    )
    
    print(f"✓ Created {len(app.agent_manager.agents)} agents")
    
    # ... 继续现有代码 ...
```

### 3. 使用 Agent

在聊天中：

```
/agent list                # 查看所有 agents

/agent info coding         # 查看 coding agent 详情

/agent switch coding       # 切换到 coding agent（TODO: 实现 session 绑定）

# 然后正常聊天，会使用 coding agent
请帮我读取 config.yaml 文件
```

### 4. 监听事件

创建 `plugins/event_logger.py`：

```python
from src.core.events import get_event_bus, EventType
from loguru import logger

# 订阅工具调用事件
event_bus = get_event_bus()

@event_bus.subscribe(EventType.TOOL_CALL)
async def log_tool_call(event):
    tool_name = event.data.get("tool_name")
    agent_id = event.data.get("agent_id", "unknown")
    logger.info(f"[{agent_id}] Tool called: {tool_name}")

@event_bus.subscribe(EventType.AGENT_START)
async def log_agent_start(event):
    agent_id = event.data.get("agent_id")
    logger.info(f"Agent {agent_id} started processing")
```

然后在 `main.py` 中导入：

```python
import plugins.event_logger  # 自动注册事件处理器
```

## 命令参考

### 基础命令

| 命令 | 说明 | 示例 |
|------|------|------|
| `/status` | 显示当前 session 状态 | `/status` |
| `/new` | 重置当前 session | `/new` |
| `/reset` | 同 /new | `/reset` |
| `/help` | 显示所有命令 | `/help` |

### Agent 管理

| 命令 | 说明 | 示例 |
|------|------|------|
| `/agent list` | 列出所有 agents | `/agent list` |
| `/agent info <id>` | 显示 agent 详情 | `/agent info coding` |
| `/agent switch <id>` | 切换到指定 agent | `/agent switch research` |

## 配置示例

### 创建不同权限的 Agent

```python
# 只读 Agent
readonly = app.agent_manager.create_agent(
    agent_id="readonly",
    description="Read-only agent",
    allowed_tools=["read_file", "list_directory", "web_search"],
)

# 管理员 Agent
admin = app.agent_manager.create_agent(
    agent_id="admin",
    description="Admin agent with full access",
    allowed_tools=None,  # 允许所有工具
)

# 受限 Agent
restricted = app.agent_manager.create_agent(
    agent_id="restricted",
    description="Restricted agent",
    allowed_tools=["read_file"],
    denied_tools=["exec", "write_file"],
)
```

### 使用不同模型

```python
# 使用 GPT-4 的 Agent
gpt4_agent = app.agent_manager.create_agent(
    agent_id="gpt4",
    description="GPT-4 powered agent",
    model="gpt4",  # 需要在 config.yaml 中配置
)

# 使用本地模型的 Agent
local_agent = app.agent_manager.create_agent(
    agent_id="local",
    description="Local model agent",
    model="qwen",
)
```

## 高级用法

### 1. 自定义命令

创建 `src/core/custom_commands.py`：

```python
from src.core.commands import BaseCommand, CommandContext, CommandResult

class StatsCommand(BaseCommand):
    """统计命令"""
    
    def __init__(self):
        super().__init__(
            name="stats",
            description="Show system statistics",
            aliases=["statistics"]
        )
    
    async def execute(self, ctx: CommandContext) -> CommandResult:
        from src.core.app import get_app
        
        app = get_app()
        
        # 收集统计信息
        total_agents = len(app.agent_manager.agents)
        total_sessions = sum(
            len(agent.sessions.sessions) 
            for agent in app.agent_manager.agents.values()
        )
        
        content = f"""📊 System Statistics

Agents: {total_agents}
Sessions: {total_sessions}
Channels: {len(app.channels)}
Tools: {len(app.executor.tools.get_schemas())}
"""
        
        return CommandResult(content=content)
```

在 `main.py` 中注册：

```python
from src.core.custom_commands import StatsCommand

# 注册自定义命令
app.orchestrator.register_command(StatsCommand())
```

### 2. Agent 间通信（即将实现）

```python
# 在一个 Agent 中调用另一个 Agent
result = await agent_send(
    target_agent="research",
    message="搜索关于 Python asyncio 的信息"
)
```

### 3. 事件驱动的工作流

```python
from src.core.events import get_event_bus, EventType, emit

# 当工具调用完成时，触发其他操作
@event_bus.subscribe(EventType.TOOL_RESULT)
async def on_tool_result(event):
    tool_name = event.data.get("tool_name")
    result = event.data.get("result")
    
    if tool_name == "web_search":
        # 自动保存搜索结果到记忆
        await emit(EventType.TOOL_CALL, {
            "tool_name": "update_memory",
            "args": {"content": result}
        })
```

## 性能考虑

### 内存使用
- 每个 Agent 约占用 2-5MB 内存
- Session 数据在内存中（可选持久化）
- 建议不超过 10 个 Agent

### 启动时间
- 每个 Agent 增加约 10-20ms 启动时间
- 延迟导入可以优化启动速度

### 响应延迟
- 命令路由增加约 5ms
- Agent 切换几乎无延迟
- 主要延迟来自 LLM 调用

## 故障排查

### Agent 不存在
```
❌ Agent 'xxx' not found
```
使用 `/agent list` 查看可用的 agents。

### 工具被拒绝
```
❌ Tool 'exec' is not allowed for this agent
```
检查 Agent 的 `allowed_tools` 和 `denied_tools` 配置。

### 命令不工作
确保消息以 `/` 开头，例如 `/status` 而不是 `status`。

## 最佳实践

### 1. Agent 职责分离
- 为不同任务创建专门的 Agent
- 限制每个 Agent 的工具权限
- 使用描述性的 agent_id

### 2. 安全考虑
- 生产环境禁用 `exec` 工具
- 使用 `denied_tools` 限制危险操作
- 定期审查 Agent 权限

### 3. 性能优化
- 不要创建过多 Agent（建议 < 10 个）
- 使用事件系统而不是轮询
- 定期清理不活跃的 sessions

## 示例场景

### 场景 1: 代码审查助手

```python
code_reviewer = app.agent_manager.create_agent(
    agent_id="reviewer",
    description="Code review assistant",
    allowed_tools=["read_file", "list_directory", "web_search"],
    # 不允许修改文件
)
```

### 场景 2: 数据分析助手

```python
analyst = app.agent_manager.create_agent(
    agent_id="analyst",
    description="Data analysis assistant",
    allowed_tools=["read_file", "exec", "web_search"],
    # 可以执行数据分析脚本
)
```

### 场景 3: 客服助手

```python
support = app.agent_manager.create_agent(
    agent_id="support",
    description="Customer support assistant",
    allowed_tools=["read_memory", "update_memory", "web_search"],
    # 只能访问知识库和搜索
)
```

## 下一步

- [ ] 实现 session 到 agent 的持久化绑定
- [ ] 添加 agent 间通信工具
- [ ] 实现 agent 创建/删除的 API
- [ ] 添加 agent 使用统计
- [ ] 实现 agent 配置的热重载

## 反馈

如有问题或建议，请提交 issue 或 PR！

---

**文档版本**: 1.0  
**更新日期**: 2026-03-05  
**适用版本**: MicroClaw 2.0+
