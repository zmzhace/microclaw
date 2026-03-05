"""核心执行引擎"""

import asyncio
from typing import Any, Dict, List, Optional

from loguru import logger

from src.core.config import Config
from src.core.errors import ProviderError, ToolError, handle_error
from src.core.session import Message, SessionManager
from src.core.system_prompt import SystemPromptBuilder
from src.providers.base import BaseProvider
from src.providers.factory import ProviderFactory
from src.tools.registry import ToolRegistry


class Request:
    """请求对象"""
    def __init__(
        self,
        session_id: str,
        user_id: str,
        channel: str,
        content: str,
        context: Optional[Dict[str, Any]] = None,
    ):
        self.session_id = session_id
        self.user_id = user_id
        self.channel = channel
        self.content = content
        self.context = context or {}


class Response:
    """响应对象"""
    def __init__(self, content: str, metadata: Optional[Dict[str, Any]] = None):
        self.content = content
        self.metadata = metadata or {}


class Executor:
    """核心执行引擎（支持多 Agent）"""

    def __init__(self, config: Config, agent_manager=None):
        self.config = config
        self.agent_manager = agent_manager  # 可选的 AgentManager
        
        # 全局 sessions（向后兼容，如果没有 agent_manager）
        self.sessions = SessionManager()
        
        # 全局 tools（会被复制到每个 Agent）
        self.tools = ToolRegistry()
        
        # 全局 providers
        self.providers: Dict[str, BaseProvider] = {}
        
        # System prompt builder（全局）
        self.system_prompt_builder = SystemPromptBuilder(config.core.workspace)
        
        # 初始化提供商
        for model_config in config.models:
            provider = ProviderFactory.create(model_config)
            self.providers[model_config.name] = provider
        
        logger.info(f"Executor initialized with {len(self.providers)} providers")

    def get_provider(self, model_name: Optional[str] = None) -> BaseProvider:
        """获取提供商"""
        name = model_name or self.config.default_model
        if name not in self.providers:
            raise ValueError(f"Provider {name} not found")
        return self.providers[name]

    async def process(self, request: Request, agent_id: Optional[str] = None) -> Response:
        """处理请求（支持多 Agent）"""
        try:
            logger.info("=" * 60)
            logger.info(f"[Executor] Processing request from {request.user_id}")
            logger.info(f"[Executor] Channel: {request.channel}")
            logger.info(f"[Executor] Agent: {agent_id or 'default'}")
            logger.info(f"[Executor] Content: {request.content[:100]}{'...' if len(request.content) > 100 else ''}")
            
            # 获取 Agent（如果有 agent_manager）
            if self.agent_manager and agent_id:
                agent = self.agent_manager.get_agent(agent_id)
                sessions = agent.sessions
                tools = agent.tools
                workspace = agent.workspace
                model_override = agent.get_model()
            else:
                # 向后兼容：使用全局 sessions 和 tools
                sessions = self.sessions
                tools = self.tools
                workspace = self.config.core.workspace
                model_override = None
            
            # 获取或创建会话
            session = sessions.get_or_create(request.session_id)
            
            # 获取会话摘要（如果有）
            summary = session.get_summary()
            
            # 构建system prompt（使用 Agent 的 workspace）
            from src.core.system_prompt import SystemPromptBuilder
            prompt_builder = SystemPromptBuilder(workspace)
            system_prompt = prompt_builder.build_system_prompt(
                channel=request.channel,
                chat_id=request.user_id,
                summary=summary
            )
            
            # 如果是新会话，添加system message
            if len(session.messages) == 0:
                session.add_message(Message(content=system_prompt, role="system"))
                logger.debug(f"[Executor] Added system prompt ({len(system_prompt)} chars)")
            
            # 添加用户消息
            session.add_message(Message(content=request.content, role="user"))
            
            # 获取提供商（考虑 Agent 的 model 覆盖）
            provider = self.get_provider(model_override)
            logger.info(f"[Executor] Using provider: {provider.__class__.__name__}")
            
            # 主循环：处理工具调用
            max_iterations = 10
            for iteration in range(max_iterations):
                logger.info(f"[Executor] Iteration {iteration + 1}/{max_iterations}")
                
                try:
                    # 调用 LLM
                    messages = session.get_messages()
                    
                    # 获取工具 schemas（考虑 Agent 的工具策略）
                    if self.agent_manager and agent_id:
                        tool_schemas = agent.get_tool_schemas()
                    else:
                        tool_schemas = tools.get_schemas()
                    
                    logger.info(f"[Executor] Calling LLM with {len(messages)} messages and {len(tool_schemas)} tools")
                    response = await provider.chat(messages, tool_schemas)
                    
                    # 如果没有工具调用，返回响应
                    if not response.get("tool_calls"):
                        content = response.get("content", "")
                        session.add_message(Message(content=content, role="assistant"))
                        logger.info(f"[Executor] ✓ Response generated ({len(content)} chars)")
                        logger.info("=" * 60)
                        return Response(content=content)
                    
                    # 执行工具调用
                    tool_calls = response["tool_calls"]
                    logger.info(f"[Executor] Executing {len(tool_calls)} tool calls")
                    
                    # 并行执行工具
                    tasks = []
                    for tool_call in tool_calls:
                        tool_name = tool_call["name"]
                        logger.info(f"[Executor]   - Tool: {tool_name}")
                        # 解析 arguments（可能是字符串或字典）
                        tool_args = tool_call["arguments"]
                        if isinstance(tool_args, str):
                            import json
                            try:
                                tool_args = json.loads(tool_args)
                            except json.JSONDecodeError:
                                tool_args = {}
                        tasks.append(tools.execute(tool_name, tool_args))
                    
                    results = await asyncio.gather(*tasks, return_exceptions=True)
                    
                    # 添加工具结果到会话
                    tool_results = []
                    for tool_call, result in zip(tool_calls, results):
                        if isinstance(result, Exception):
                            error_msg = handle_error(result, f"Tool {tool_call['name']}")
                            logger.error(f"[Executor] Tool {tool_call['name']} failed: {result}")
                            tool_results.append({
                                "tool_call_id": tool_call.get("id"),
                                "content": f"Error: {error_msg}",
                            })
                        else:
                            logger.info(f"[Executor] Tool {tool_call['name']} succeeded")
                            tool_results.append({
                                "tool_call_id": tool_call.get("id"),
                                "content": str(result),
                            })
                    
                    session.add_message(
                        Message(
                            content="",
                            role="assistant",
                            tool_calls=tool_calls,
                            tool_results=tool_results,
                        )
                    )
                
                except Exception as e:
                    error_msg = handle_error(e, "Executor iteration")
                    logger.error(f"[Executor] Iteration failed: {e}", exc_info=True)
                return Response(content=f"An error occurred during processing: {error_msg}")
            
            # 达到最大迭代次数
            logger.warning(f"[Executor] Reached max iterations ({max_iterations})")
            logger.info("=" * 60)
            return Response(content="Sorry, processing timed out.")
        
        except Exception as e:
            error_msg = handle_error(e, "Executor")
            logger.error(f"[Executor] Fatal error: {e}", exc_info=True)
            return Response(content=f"An error occurred: {error_msg}")

    async def close(self) -> None:
        """关闭执行器"""
        logger.info("Closing executor")
        for provider in self.providers.values():
            await provider.close()
