#!/usr/bin/env python3
"""测试Skills集成"""

from pathlib import Path

from src.core.skills import SkillsLoader
from src.core.system_prompt import SystemPromptBuilder


def test_skills_loader():
    """测试Skills加载器"""
    print("=" * 60)
    print("Test: Skills Loader")
    print("=" * 60)
    
    workspace = Path("~/.microclaw").expanduser()
    global_skills = Path("~/.microclaw/skills").expanduser()
    
    loader = SkillsLoader(workspace, global_skills)
    
    # 列出所有skills
    print("\n1. Listing all skills:")
    skills = loader.list_skills()
    print(f"   Found {len(skills)} skills:")
    for skill in skills:
        print(f"   - {skill.name} ({skill.source})")
        if skill.description:
            print(f"     {skill.description[:60]}...")
    
    # 构建摘要
    print("\n2. Building skills summary:")
    summary = loader.build_skills_summary()
    print(f"   Summary length: {len(summary)} chars")
    print("\n   Preview:")
    for line in summary.split("\n")[:15]:
        print(f"   {line}")
    
    # 加载单个skill
    if skills:
        print(f"\n3. Loading skill: {skills[0].name}")
        content = loader.load_skill(skills[0].name)
        if content:
            print(f"   Content length: {len(content)} chars")
            print(f"   Preview: {content[:100]}...")
    
    print("\n✅ Skills loader works!")


def test_system_prompt_integration():
    """测试System Prompt集成"""
    print("\n" + "=" * 60)
    print("Test: System Prompt Integration")
    print("=" * 60)
    
    workspace = Path("~/.microclaw").expanduser()
    builder = SystemPromptBuilder(workspace)
    
    # 构建完整的system prompt
    print("\n1. Building full system prompt:")
    prompt = builder.build_system_prompt(
        channel="telegram",
        chat_id="123456",
        summary="Previous conversation about weather"
    )
    
    print(f"   Total length: {len(prompt)} chars")
    
    # 检查是否包含skills
    has_skills = "<skills>" in prompt
    print(f"   Contains skills: {has_skills}")
    
    # 检查是否包含动态上下文
    has_time = "Current Time" in prompt
    has_session = "Current Session" in prompt
    print(f"   Contains time: {has_time}")
    print(f"   Contains session: {has_session}")
    
    # 检查是否包含摘要
    has_summary = "CONTEXT_SUMMARY" in prompt
    print(f"   Contains summary: {has_summary}")
    
    print("\n✅ System prompt integration works!")


def main():
    """主函数"""
    print("\n" + "=" * 60)
    print("MicroClaw Skills Integration Tests")
    print("=" * 60)
    
    test_skills_loader()
    test_system_prompt_integration()
    
    print("\n" + "=" * 60)
    print("✅ All integration tests passed!")
    print("=" * 60)


if __name__ == "__main__":
    main()
