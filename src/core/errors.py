"""错误处理"""


class MicroClawError(Exception):
    """MicroClaw基础异常"""

    pass


class ConfigError(MicroClawError):
    """配置错误"""

    pass


class ProviderError(MicroClawError):
    """Provider错误"""

    pass


class ToolError(MicroClawError):
    """工具执行错误"""

    pass


class ChannelError(MicroClawError):
    """渠道错误"""

    pass


class SessionError(MicroClawError):
    """会话错误"""

    pass


class MCPError(MicroClawError):
    """MCP错误"""

    pass


def handle_error(error: Exception, context: str = "") -> str:
    """统一错误处理"""
    from loguru import logger

    error_msg = str(error)
    error_type = type(error).__name__

    if context:
        logger.error(f"[{context}] {error_type}: {error_msg}")
    else:
        logger.error(f"{error_type}: {error_msg}")

    # Return user-friendly error messages
    if isinstance(error, ProviderError):
        return f"AI service error: {error_msg}"
    elif isinstance(error, ToolError):
        return f"Tool execution failed: {error_msg}"
    elif isinstance(error, ChannelError):
        return f"Message sending failed: {error_msg}"
    elif isinstance(error, ConfigError):
        return f"Configuration error: {error_msg}"
    else:
        return f"An error occurred: {error_msg}"
