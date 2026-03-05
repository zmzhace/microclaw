"""Orchestrator - 请求编排和路由"""

from typing import Optional

from loguru import logger

from src.core.agent_manager import AgentManager
from src.core.commands import CommandContext, CommandRegistry, CommandResult
from src.core.config import Config
from src.core.executor import Executor, Request, Response


class Orchestrator:
    """
    请求编排器
    
    职责：
    1. 命令路由 - 处理 /command 格式的命令
    2. Agent 路由 - 将请求路由到正确的 Agent
    3. 中间件 - 预处理和后处理请求
    """
    
    def __init__(
        self,
        config: Config,
        agent_manager: AgentManager,
        executor: Executor,
    ):
        self.config = config
        self.agent_manager = agent_manager
        self.executor = executor
        
        # 命令注册表
        self.commands = CommandRegistry()
        
        logger.info("Orchestrator initialized")
    
    def _parse_command(self, content: str) -> tuple[Optional[str], list[str], str]:
        """
        解析命令
        
        Returns:
            (command_name, args, remaining_content)
            如果不是命令，返回 (None, [], content)
        """
        content = content.strip()
        
        if not content.startswith("/"):
            return None, [], content
        
        # 移除开头的 /
        content = content[1:]
        
        # 分割命令和参数
        parts = content.split(maxsplit=1)
        
        if len(parts) == 0:
            return None, [], content
        
        command = parts[0].lower()
        remaining = parts[1] if len(parts) > 1 else ""
        
        # 进一步分割参数
        args = remaining.split() if remaining else []
        
        return command, args, remaining
    
    async def process(self, request: Request) -> Response:
        """
        处理请求
        
        流程：
        1. 解析命令（如果是命令）
        2. 执行命令或路由到 Agent
        3. 返回响应
        """
        try:
            # 1. 解析命令
            command, args, remaining = self._parse_command(request.content)
            
            # 2. 如果是命令，执行命令
            if command:
                logger.info(f"Processing command: /{command}")
                
                # 解析 Agent ID（可以从 context 中获取，或使用默认）
                agent_id = request.context.get("agent_id")
                agent_id = self.agent_manager.resolve_agent_id(
                    request.session_id,
                    agent_id
                )
                
                # 创建命令上下文
                ctx = CommandContext(
                    user_id=request.user_id,
                    session_id=request.session_id,
                    channel=request.channel,
                    agent_id=agent_id,
                    args=args,
                    raw_message=request.content,
                )
                
                # 执行命令
                result = await self.commands.execute(command, ctx)
                
                if result:
                    return Response(
                        content=result.content,
                        metadata=result.metadata
                    )
                else:
                    # 命令不存在
                    return Response(
                        content=f"❌ Unknown command: /{command}\n"
                        f"Type /help to see available commands."
                    )
            
            # 3. 不是命令，路由到 Agent
            agent_id = request.context.get("agent_id")
            agent_id = self.agent_manager.resolve_agent_id(
                request.session_id,
                agent_id
            )
            
            logger.info(f"Routing to agent: {agent_id}")
            
            # 添加 agent_id 到 context
            request.context["agent_id"] = agent_id
            
            # 调用 Executor
            response = await self.executor.process(request, agent_id=agent_id)
            
            return response
        
        except Exception as e:
            logger.error(f"Orchestrator error: {e}", exc_info=True)
            return Response(
                content=f"An error occurred: {str(e)}"
            )
    
    def register_command(self, command):
        """注册自定义命令"""
        self.commands.register(command)
        logger.info(f"Registered custom command: /{command.name}")
