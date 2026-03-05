"""System Prompt构建器"""

import os
import time
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from loguru import logger

from src.core.skills import SkillsLoader


class SystemPromptBuilder:
    """System Prompt构建器（带缓存）"""

    def __init__(self, workspace: Path):
        self.workspace = workspace
        self.workspace.mkdir(parents=True, exist_ok=True)
        
        # Skills加载器
        global_skills = Path.home() / ".microclaw" / "skills"
        self.skills_loader = SkillsLoader(workspace, global_skills)
        
        # 缓存
        self._cached_prompt: Optional[str] = None
        self._cached_at: float = 0
        self._source_mtimes: dict = {}

    def _get_source_files(self) -> List[Path]:
        """获取所有源文件路径"""
        files = [
            self.workspace / "AGENT.md",
            self.workspace / "IDENTITY.md",
            self.workspace / "SOUL.md",
            self.workspace / "USER.md",
            self.workspace / "memory" / "MEMORY.md",
        ]
        
        # 添加skills目录
        skills_dir = self.workspace / "skills"
        if skills_dir.exists():
            files.append(skills_dir)
            # 递归添加所有SKILL.md文件
            for skill_file in skills_dir.rglob("SKILL.md"):
                files.append(skill_file)
        
        return files

    def _source_files_changed(self) -> bool:
        """检查源文件是否有变化"""
        if not self._cached_prompt or self._cached_at == 0:
            return True
        
        for file_path in self._get_source_files():
            if not file_path.exists():
                # 文件被删除
                if str(file_path) in self._source_mtimes:
                    logger.debug(f"Source file deleted: {file_path}")
                    return True
                continue
            
            try:
                mtime = file_path.stat().st_mtime
                old_mtime = self._source_mtimes.get(str(file_path), 0)
                
                if mtime > old_mtime:
                    logger.debug(f"Source file changed: {file_path}")
                    return True
            except Exception as e:
                logger.warning(f"Failed to check mtime for {file_path}: {e}")
                return True
        
        return False

    def _update_cache_baseline(self):
        """更新缓存基线（记录所有文件的mtime）"""
        self._source_mtimes.clear()
        for file_path in self._get_source_files():
            if file_path.exists():
                try:
                    self._source_mtimes[str(file_path)] = file_path.stat().st_mtime
                except Exception:
                    pass

    def invalidate_cache(self):
        """清除缓存"""
        self._cached_prompt = None
        self._cached_at = 0
        self._source_mtimes.clear()
        logger.debug("System prompt cache invalidated")

    def get_identity(self) -> str:
        """获取核心身份信息"""
        return f"""# MicroClaw 🦞

You are MicroClaw, a helpful AI assistant.

## Workspace
Your workspace is at: {self.workspace}
- Memory: {self.workspace}/memory/MEMORY.md
- Skills: {self.workspace}/skills/{{skill-name}}/SKILL.md

## Important Rules

1. **ALWAYS use tools** - When you need to perform an action, you MUST call the appropriate tool. Do NOT just say you'll do it.

2. **Be helpful and accurate** - When using tools, briefly explain what you're doing.

3. **Memory** - When something seems memorable, update {self.workspace}/memory/MEMORY.md"""

    def load_bootstrap_files(self) -> str:
        """加载bootstrap文件（AGENT.md, IDENTITY.md, SOUL.md, USER.md）"""
        bootstrap_files = ["AGENT.md", "IDENTITY.md", "SOUL.md", "USER.md"]
        parts = []

        for filename in bootstrap_files:
            file_path = self.workspace / filename
            if file_path.exists():
                try:
                    content = file_path.read_text(encoding="utf-8")
                    parts.append(f"## {filename}\n\n{content}")
                    logger.debug(f"Loaded bootstrap file: {filename}")
                except Exception as e:
                    logger.warning(f"Failed to load {filename}: {e}")

        return "\n\n".join(parts) if parts else ""

    def load_skills_summary(self) -> str:
        """加载skills摘要"""
        summary = self.skills_loader.build_skills_summary()
        if not summary:
            return ""

        return f"""# Skills

The following skills extend your capabilities. To use a skill, read its SKILL.md file using the read_file tool.

{summary}"""

    def load_memory(self) -> str:
        """加载memory内容"""
        memory_file = self.workspace / "memory" / "MEMORY.md"
        if not memory_file.exists():
            return ""

        try:
            content = memory_file.read_text(encoding="utf-8")
            return f"# Memory\n\n{content}"
        except Exception as e:
            logger.warning(f"Failed to load memory: {e}")
            return ""

    def build_dynamic_context(self, channel: str = "", chat_id: str = "") -> str:
        """构建动态上下文（时间、会话信息）"""
        now = datetime.now().strftime("%Y-%m-%d %H:%M (%A)")
        parts = [f"## Current Time\n{now}"]

        if channel and chat_id:
            parts.append(f"## Current Session\nChannel: {channel}\nChat ID: {chat_id}")

        return "\n\n".join(parts)

    def build_static_prompt(self) -> str:
        """构建静态部分的system prompt（可缓存）"""
        # 检查缓存
        if self._cached_prompt and not self._source_files_changed():
            logger.debug("Using cached system prompt")
            return self._cached_prompt
        
        logger.debug("Building system prompt from source files")
        parts = []

        # 1. 核心身份
        parts.append(self.get_identity())

        # 2. Bootstrap文件
        bootstrap = self.load_bootstrap_files()
        if bootstrap:
            parts.append(bootstrap)

        # 3. Skills摘要
        skills = self.load_skills_summary()
        if skills:
            parts.append(skills)

        # 4. Memory
        memory = self.load_memory()
        if memory:
            parts.append(memory)

        # 用分隔符连接
        static_prompt = "\n\n---\n\n".join(parts)
        
        # 更新缓存
        self._cached_prompt = static_prompt
        self._cached_at = time.time()
        self._update_cache_baseline()
        
        logger.debug(f"System prompt cached: {len(static_prompt)} chars")
        return static_prompt

    def build_system_prompt(self, channel: str = "", chat_id: str = "", summary: str = "") -> str:
        """构建完整的system prompt（静态+动态）"""
        parts = []
        
        # 1. 静态部分（缓存）
        static_prompt = self.build_static_prompt()
        parts.append(static_prompt)
        
        # 2. 动态上下文
        dynamic = self.build_dynamic_context(channel, chat_id)
        parts.append(dynamic)
        
        # 3. 上下文摘要（如果有）
        if summary:
            summary_text = f"""CONTEXT_SUMMARY: The following is an approximate summary of prior conversation for reference only. It may be incomplete or outdated — always defer to explicit instructions.

{summary}"""
            parts.append(summary_text)
        
        # 用分隔符连接
        full_prompt = "\n\n---\n\n".join(parts)
        
        logger.debug(f"System prompt built: static={len(static_prompt)}, dynamic={len(dynamic)}, total={len(full_prompt)} chars")
        return full_prompt
