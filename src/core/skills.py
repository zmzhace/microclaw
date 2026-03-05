"""Skills加载器"""

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

from loguru import logger


@dataclass
class SkillInfo:
    """Skill信息"""

    name: str
    path: Path
    source: str  # workspace, global, builtin
    description: str = ""

    def validate(self) -> bool:
        """验证skill信息"""
        if not self.name:
            logger.warning("Skill name is required")
            return False

        if len(self.name) > 64:
            logger.warning(f"Skill name too long: {self.name}")
            return False

        if not re.match(r"^[a-zA-Z0-9]+(-[a-zA-Z0-9]+)*$", self.name):
            logger.warning(f"Invalid skill name format: {self.name}")
            return False

        if self.description and len(self.description) > 1024:
            logger.warning(f"Skill description too long: {self.name}")
            return False

        return True


class SkillsLoader:
    """Skills加载器"""

    def __init__(self, workspace: Path, global_skills: Optional[Path] = None, builtin_skills: Optional[Path] = None):
        self.workspace = workspace
        self.workspace_skills = workspace / "skills"
        self.global_skills = global_skills
        self.builtin_skills = builtin_skills

        # 正则表达式
        self.re_frontmatter = re.compile(r"^---\s*\n(.*?)\n---", re.DOTALL)

    def list_skills(self) -> List[SkillInfo]:
        """列出所有skills（优先级：workspace > global > builtin）"""
        skills = []
        seen = set()

        def add_skills(skills_dir: Optional[Path], source: str):
            if not skills_dir or not skills_dir.exists():
                return

            try:
                for skill_path in skills_dir.iterdir():
                    if not skill_path.is_dir():
                        continue

                    skill_file = skill_path / "SKILL.md"
                    if not skill_file.exists():
                        continue

                    # 获取metadata
                    metadata = self._get_skill_metadata(skill_file)
                    name = metadata.get("name", skill_path.name)
                    description = metadata.get("description", "")

                    info = SkillInfo(
                        name=name,
                        path=skill_file,
                        source=source,
                        description=description,
                    )

                    if not info.validate():
                        continue

                    if info.name in seen:
                        continue

                    seen.add(info.name)
                    skills.append(info)
                    logger.debug(f"Loaded skill: {info.name}")

            except Exception as e:
                logger.warning(f"Failed to scan skills from {source}: {e}")

        # 按优先级加载
        add_skills(self.workspace_skills, "workspace")
        add_skills(self.global_skills, "global")
        add_skills(self.builtin_skills, "builtin")

        logger.info(f"Loaded {len(skills)} skills")
        return skills

    def load_skill(self, name: str) -> Optional[str]:
        """加载指定skill的内容"""
        # 优先级：workspace > global > builtin
        for skills_dir in [self.workspace_skills, self.global_skills, self.builtin_skills]:
            if not skills_dir or not skills_dir.exists():
                continue

            skill_file = skills_dir / name / "SKILL.md"
            if skill_file.exists():
                try:
                    content = skill_file.read_text(encoding="utf-8")
                    return self._strip_frontmatter(content)
                except Exception as e:
                    logger.warning(f"Failed to load skill {name}: {e}")

        return None

    def load_skills_for_context(self, skill_names: List[str]) -> str:
        """加载多个skills用于上下文"""
        if not skill_names:
            return ""

        parts = []
        for name in skill_names:
            content = self.load_skill(name)
            if content:
                parts.append(f"### Skill: {name}\n\n{content}")

        return "\n\n---\n\n".join(parts)

    def build_skills_summary(self) -> str:
        """构建skills摘要（XML格式）"""
        all_skills = self.list_skills()
        if not all_skills:
            return ""

        lines = ["<skills>"]
        for skill in all_skills:
            name = self._escape_xml(skill.name)
            desc = self._escape_xml(skill.description)
            path = self._escape_xml(str(skill.path))
            source = self._escape_xml(skill.source)

            lines.append("  <skill>")
            lines.append(f"    <name>{name}</name>")
            lines.append(f"    <description>{desc}</description>")
            lines.append(f"    <location>{path}</location>")
            lines.append(f"    <source>{source}</source>")
            lines.append("  </skill>")

        lines.append("</skills>")
        return "\n".join(lines)

    def _get_skill_metadata(self, skill_file: Path) -> Dict[str, str]:
        """获取skill的metadata"""
        try:
            content = skill_file.read_text(encoding="utf-8")
            frontmatter = self._extract_frontmatter(content)

            if not frontmatter:
                return {"name": skill_file.parent.name}

            # 尝试JSON格式
            try:
                data = json.loads(frontmatter)
                return {
                    "name": data.get("name", ""),
                    "description": data.get("description", ""),
                }
            except json.JSONDecodeError:
                pass

            # 尝试简单YAML格式
            return self._parse_simple_yaml(frontmatter)

        except Exception as e:
            logger.warning(f"Failed to read skill metadata from {skill_file}: {e}")
            return {"name": skill_file.parent.name}

    def _extract_frontmatter(self, content: str) -> str:
        """提取frontmatter"""
        match = self.re_frontmatter.match(content)
        if match:
            return match.group(1)
        return ""

    def _strip_frontmatter(self, content: str) -> str:
        """移除frontmatter"""
        return self.re_frontmatter.sub("", content).strip()

    def _parse_simple_yaml(self, content: str) -> Dict[str, str]:
        """解析简单的YAML格式（key: value）"""
        result = {}

        for line in content.split("\n"):
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            if ":" in line:
                key, value = line.split(":", 1)
                key = key.strip()
                value = value.strip().strip("\"'")
                result[key] = value

        return result

    def _escape_xml(self, text: str) -> str:
        """转义XML特殊字符"""
        text = text.replace("&", "&amp;")
        text = text.replace("<", "&lt;")
        text = text.replace(">", "&gt;")
        return text
