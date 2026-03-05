"""
MicroClaw - Ultra-lightweight AI assistant in Python
"""

from src.core.app import MicroClaw
from src.core.config import Config
from src.tools.base import Tool
from src.channels.base import BaseChannel

__version__ = "2.0.0"
__all__ = ["MicroClaw", "Config", "Tool", "BaseChannel"]
