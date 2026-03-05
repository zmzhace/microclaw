"""Agent Manager - 管理多个 Agent"""

from pathlib import Path
from typing import Dict, Optional

from loguru import logger

from src.core.agent import Agent, AgentConfig
from src.core.config import Config


class AgentManager:
    """
    Agent 管理器
    
    负责：
    - Agent 的创建和注册
    - Agent 的查找和路由
    - Agent 配置管理
    """
    
    def __init__(self, config: Config):
        self.config = config
        self.agents: Dict[str, Agent] = {}
        self.default_agent_id = "default"
        
        # 创建默认 Agent
        self._create_default_agent()
        
        logger.info(f"AgentManager initialized with default agent: {self.default_agent_id}")
    
    def _create_default_agent(self) -> None:
        """创建默认 Agent"""
        workspace = Path(self.config.core.workspace)
        
        agent_config = AgentConfig(
            agent_id=self.default_agent_id,
            workspace=workspace,
            model=None,  # 使用全局默认
            description="Default agent",
        )
        
        agent = Agent(agent_config)
        self.agents[self.default_agent_id] = agent
    
    def create_agent(
        self,
        agent_id: str,
        workspace: Optional[Path] = None,
        model: Optional[str] = None,
        description: str = "",
        **kwargs
    ) -> Agent:
        """
        创建新 Agent
        
        Args:
            agent_id: Agent ID
            workspace: Agent workspace（None 表示使用 workspace/agents/{agent_id}）
            model: Agent 使用的模型（None 表示使用全局默认）
            description: Agent 描述
            **kwargs: 其他配置参数
        
        Returns:
            创建的 Agent
        """
        if agent_id in self.agents:
            logger.warning(f"Agent '{agent_id}' already exists, returning existing agent")
            return self.agents[agent_id]
        
        # 确定 workspace
        if workspace is None:
            base_workspace = Path(self.config.core.workspace)
            workspace = base_workspace / "agents" / agent_id
        
        # 创建配置
        agent_config = AgentConfig(
            agent_id=agent_id,
            workspace=workspace,
            model=model,
            description=description,
            **kwargs
        )
        
        # 创建 Agent
        agent = Agent(agent_config)
        self.agents[agent_id] = agent
        
        logger.info(f"Created agent '{agent_id}' at {workspace}")
        return agent
    
    def get_agent(self, agent_id: Optional[str] = None) -> Agent:
        """
        获取 Agent
        
        Args:
            agent_id: Agent ID（None 表示获取默认 Agent）
        
        Returns:
            Agent 实例
        
        Raises:
            ValueError: Agent 不存在
        """
        if agent_id is None:
            agent_id = self.default_agent_id
        
        if agent_id not in self.agents:
            raise ValueError(f"Agent '{agent_id}' not found")
        
        return self.agents[agent_id]
    
    def has_agent(self, agent_id: str) -> bool:
        """检查 Agent 是否存在"""
        return agent_id in self.agents
    
    def list_agents(self) -> list[str]:
        """列出所有 Agent ID"""
        return list(self.agents.keys())
    
    def get_agents_info(self) -> list[Dict]:
        """获取所有 Agent 的信息"""
        return [agent.get_info() for agent in self.agents.values()]
    
    def remove_agent(self, agent_id: str) -> bool:
        """
        移除 Agent
        
        Args:
            agent_id: Agent ID
        
        Returns:
            是否成功移除
        """
        if agent_id == self.default_agent_id:
            logger.warning("Cannot remove default agent")
            return False
        
        if agent_id not in self.agents:
            logger.warning(f"Agent '{agent_id}' not found")
            return False
        
        del self.agents[agent_id]
        logger.info(f"Removed agent '{agent_id}'")
        return True
    
    def resolve_agent_id(
        self,
        session_id: str,
        explicit_agent_id: Optional[str] = None
    ) -> str:
        """
        解析 Agent ID
        
        策略：
        1. 如果明确指定了 agent_id，使用指定的
        2. 如果 session 已经绑定了 agent，使用绑定的
        3. 否则使用默认 agent
        
        Args:
            session_id: Session ID
            explicit_agent_id: 明确指定的 Agent ID
        
        Returns:
            解析后的 Agent ID
        """
        # 1. 明确指定
        if explicit_agent_id:
            if self.has_agent(explicit_agent_id):
                return explicit_agent_id
            else:
                logger.warning(f"Agent '{explicit_agent_id}' not found, using default")
                return self.default_agent_id
        
        # 2. Session 绑定（TODO: 实现 session -> agent 映射）
        # 这里可以添加 session 到 agent 的映射逻辑
        
        # 3. 默认
        return self.default_agent_id
    
    def __repr__(self) -> str:
        return f"AgentManager(agents={len(self.agents)})"
