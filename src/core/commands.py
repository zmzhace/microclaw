"""命令系统 - 处理用户命令"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from loguru import logger


class CommandContext:
    """命令上下文"""
    def __init__(
        self,
        user_id: str,
        session_id: str,
        channel: str,
        agent_id: str,
        args: list[str],
        raw_message: str,
    ):
        self.user_id = user_id
        self.session_id = session_id
        self.channel = channel
        self.agent_id = agent_id
        self.args = args
        self.raw_message = raw_message


class CommandResult:
    """命令结果"""
    def __init__(
        self,
        content: str,
        handled: bool = True,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        self.content = content
        self.handled = handled
        self.metadata = metadata or {}


class BaseCommand(ABC):
    """命令基类"""
    
    def __init__(self, name: str, description: str, aliases: list[str] = None):
        self.name = name
        self.description = description
        self.aliases = aliases or []
    
    @abstractmethod
    async def execute(self, ctx: CommandContext) -> CommandResult:
        """执行命令"""
        pass
    
    def matches(self, command: str) -> bool:
        """检查命令是否匹配"""
        return command == self.name or command in self.aliases


class StatusCommand(BaseCommand):
    """状态命令 - 显示当前 session 状态"""
    
    def __init__(self):
        super().__init__(
            name="status",
            description="Show session status",
            aliases=["info"]
        )
    
    async def execute(self, ctx: CommandContext) -> CommandResult:
        from src.core.app import get_app
        
        app = get_app()
        agent = app.agent_manager.get_agent(ctx.agent_id)
        session = agent.sessions.get_or_create(ctx.session_id)
        
        info = [
            f"📊 Session Status",
            f"",
            f"Agent: {ctx.agent_id}",
            f"Session: {ctx.session_id}",
            f"Messages: {len(session.messages)}",
            f"Model: {agent.get_model(app.config.default_model)}",
            f"Tools: {len(agent.get_allowed_tools())}",
        ]
        
        if session.summary:
            info.append(f"Summary: {session.summary[:100]}...")
        
        return CommandResult(content="\n".join(info))


class NewCommand(BaseCommand):
    """新建会话命令"""
    
    def __init__(self):
        super().__init__(
            name="new",
            description="Start a new session",
            aliases=["reset"]
        )
    
    async def execute(self, ctx: CommandContext) -> CommandResult:
        from src.core.app import get_app
        
        app = get_app()
        agent = app.agent_manager.get_agent(ctx.agent_id)
        
        # 重置 session
        if ctx.session_id in agent.sessions.sessions:
            del agent.sessions.sessions[ctx.session_id]
        
        logger.info(f"Reset session {ctx.session_id} for agent {ctx.agent_id}")
        
        return CommandResult(content="✅ Session reset. Starting fresh!")


class AgentCommand(BaseCommand):
    """Agent 管理命令"""
    
    def __init__(self):
        super().__init__(
            name="agent",
            description="Manage agents",
            aliases=[]
        )
    
    async def execute(self, ctx: CommandContext) -> CommandResult:
        from src.core.app import get_app
        
        app = get_app()
        
        # /agent list - 列出所有 agents
        if len(ctx.args) == 0 or ctx.args[0] == "list":
            agents_info = app.agent_manager.get_agents_info()
            
            lines = ["🤖 Available Agents:", ""]
            for info in agents_info:
                active = "✓" if info["agent_id"] == ctx.agent_id else " "
                lines.append(
                    f"[{active}] {info['agent_id']}: {info['description']} "
                    f"({info['sessions']} sessions, {info['tools']} tools)"
                )
            
            return CommandResult(content="\n".join(lines))
        
        # /agent switch <agent_id> - 切换 agent（TODO: 实现 session 绑定）
        elif ctx.args[0] == "switch" and len(ctx.args) > 1:
            target_agent_id = ctx.args[1]
            
            if not app.agent_manager.has_agent(target_agent_id):
                return CommandResult(
                    content=f"❌ Agent '{target_agent_id}' not found"
                )
            
            # TODO: 实现 session -> agent 绑定
            return CommandResult(
                content=f"✅ Switched to agent '{target_agent_id}'\n"
                f"(Note: Session binding not yet implemented)"
            )
        
        # /agent info <agent_id> - 显示 agent 信息
        elif ctx.args[0] == "info" and len(ctx.args) > 1:
            target_agent_id = ctx.args[1]
            
            if not app.agent_manager.has_agent(target_agent_id):
                return CommandResult(
                    content=f"❌ Agent '{target_agent_id}' not found"
                )
            
            agent = app.agent_manager.get_agent(target_agent_id)
            info = agent.get_info()
            
            lines = [
                f"🤖 Agent: {info['agent_id']}",
                f"",
                f"Description: {info['description']}",
                f"Workspace: {info['workspace']}",
                f"Model: {info['model'] or 'default'}",
                f"Sessions: {info['sessions']}",
                f"Tools: {info['tools']}",
            ]
            
            return CommandResult(content="\n".join(lines))
        
        else:
            return CommandResult(
                content="Usage:\n"
                "  /agent list - List all agents\n"
                "  /agent switch <agent_id> - Switch to agent\n"
                "  /agent info <agent_id> - Show agent info"
            )


class HelpCommand(BaseCommand):
    """帮助命令"""
    
    def __init__(self):
        super().__init__(
            name="help",
            description="Show available commands",
            aliases=["?"]
        )
    
    async def execute(self, ctx: CommandContext) -> CommandResult:
        from src.core.app import get_app
        
        app = get_app()
        commands = list(app.orchestrator.commands.commands.values())
        
        lines = ["📖 Available Commands:", ""]
        for cmd in commands:
            aliases = f" ({', '.join(cmd.aliases)})" if cmd.aliases else ""
            lines.append(f"/{cmd.name}{aliases} - {cmd.description}")
        
        return CommandResult(content="\n".join(lines))


class CommandRegistry:
    """命令注册表"""
    
    def __init__(self):
        self.commands: Dict[str, BaseCommand] = {}
        
        # 注册内置命令
        self._register_builtin_commands()
    
    def _register_builtin_commands(self):
        """注册内置命令"""
        builtin = [
            StatusCommand(),
            NewCommand(),
            AgentCommand(),
            HelpCommand(),
        ]
        
        for cmd in builtin:
            self.register(cmd)
    
    def register(self, command: BaseCommand):
        """注册命令"""
        self.commands[command.name] = command
        logger.debug(f"Registered command: /{command.name}")
    
    def get_command(self, name: str) -> Optional[BaseCommand]:
        """获取命令"""
        # 直接匹配
        if name in self.commands:
            return self.commands[name]
        
        # 别名匹配
        for cmd in self.commands.values():
            if cmd.matches(name):
                return cmd
        
        return None
    
    async def execute(
        self,
        command: str,
        ctx: CommandContext
    ) -> Optional[CommandResult]:
        """
        执行命令
        
        Returns:
            CommandResult 如果命令被处理
            None 如果命令不存在
        """
        cmd = self.get_command(command)
        if cmd is None:
            return None
        
        logger.info(f"Executing command: /{command} (agent={ctx.agent_id})")
        
        try:
            result = await cmd.execute(ctx)
            return result
        except Exception as e:
            logger.error(f"Command /{command} failed: {e}", exc_info=True)
            return CommandResult(
                content=f"❌ Command failed: {str(e)}",
                handled=True
            )
