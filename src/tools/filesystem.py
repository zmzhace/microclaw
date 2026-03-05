"""文件系统工具"""

from pathlib import Path
from typing import Any, Dict

from src.tools.base import Tool


class ReadFileTool(Tool):
    """读取文件工具"""

    def __init__(self, workspace: Path, restrict: bool = True):
        self.workspace = workspace
        self.restrict = restrict

    @property
    def name(self) -> str:
        return "read_file"

    @property
    def description(self) -> str:
        return "Read the contents of a file"

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path to the file to read",
                }
            },
            "required": ["path"],
        }

    async def execute(self, **kwargs) -> str:
        path = kwargs.get("path")
        if not path:
            return "Error: path parameter is required"

        file_path = Path(path)
        
        # 安全检查
        if self.restrict:
            try:
                resolved = (self.workspace / file_path).resolve()
                if not str(resolved).startswith(str(self.workspace.resolve())):
                    return f"Error: Access denied - path outside workspace"
            except Exception as e:
                return f"Error: Invalid path - {e}"
        else:
            resolved = file_path

        try:
            content = resolved.read_text(encoding="utf-8")
            return content
        except FileNotFoundError:
            return f"Error: File not found: {path}"
        except PermissionError:
            return f"Error: Permission denied: {path}"
        except Exception as e:
            return f"Error reading file: {e}"


class WriteFileTool(Tool):
    """写入文件工具"""

    def __init__(self, workspace: Path, restrict: bool = True):
        self.workspace = workspace
        self.restrict = restrict

    @property
    def name(self) -> str:
        return "write_file"

    @property
    def description(self) -> str:
        return "Write content to a file"

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path to the file to write",
                },
                "content": {
                    "type": "string",
                    "description": "Content to write to the file",
                },
            },
            "required": ["path", "content"],
        }

    async def execute(self, **kwargs) -> str:
        path = kwargs.get("path")
        content = kwargs.get("content")
        
        if not path:
            return "Error: path parameter is required"
        if content is None:
            return "Error: content parameter is required"

        file_path = Path(path)
        
        # 安全检查
        if self.restrict:
            try:
                resolved = (self.workspace / file_path).resolve()
                if not str(resolved).startswith(str(self.workspace.resolve())):
                    return f"Error: Access denied - path outside workspace"
            except Exception as e:
                return f"Error: Invalid path - {e}"
        else:
            resolved = file_path

        try:
            # 创建父目录
            resolved.parent.mkdir(parents=True, exist_ok=True)
            
            # 写入文件
            resolved.write_text(content, encoding="utf-8")
            return f"Successfully wrote {len(content)} characters to {path}"
        except PermissionError:
            return f"Error: Permission denied: {path}"
        except Exception as e:
            return f"Error writing file: {e}"


class ListDirectoryTool(Tool):
    """列出目录工具"""

    def __init__(self, workspace: Path, restrict: bool = True):
        self.workspace = workspace
        self.restrict = restrict

    @property
    def name(self) -> str:
        return "list_directory"

    @property
    def description(self) -> str:
        return "List files and directories in a directory"

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path to the directory to list (default: workspace root)",
                    "default": ".",
                }
            },
        }

    async def execute(self, **kwargs) -> str:
        path = kwargs.get("path", ".")
        dir_path = Path(path)
        
        # 安全检查
        if self.restrict:
            try:
                resolved = (self.workspace / dir_path).resolve()
                if not str(resolved).startswith(str(self.workspace.resolve())):
                    return f"Error: Access denied - path outside workspace"
            except Exception as e:
                return f"Error: Invalid path - {e}"
        else:
            resolved = dir_path

        try:
            if not resolved.is_dir():
                return f"Error: Not a directory: {path}"

            items = []
            for item in sorted(resolved.iterdir()):
                item_type = "dir" if item.is_dir() else "file"
                size = item.stat().st_size if item.is_file() else 0
                items.append(f"{item_type:4} {size:>10} {item.name}")

            if not items:
                return f"Directory is empty: {path}"

            return "\n".join([f"Contents of {path}:", ""] + items)
        except PermissionError:
            return f"Error: Permission denied: {path}"
        except Exception as e:
            return f"Error listing directory: {e}"
