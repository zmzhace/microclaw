"""Web 搜索工具"""

import asyncio
from typing import Any, Dict, Optional

import aiohttp
from loguru import logger

from src.tools.base import Tool


class DuckDuckGoSearchTool(Tool):
    """DuckDuckGo 搜索工具"""

    def __init__(self, max_results: int = 5):
        self.max_results = max_results

    @property
    def name(self) -> str:
        return "web_search"

    @property
    def description(self) -> str:
        return "Search the web using DuckDuckGo"

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query",
                },
                "max_results": {
                    "type": "integer",
                    "description": f"Maximum number of results (default: {self.max_results})",
                    "default": self.max_results,
                },
            },
            "required": ["query"],
        }

    async def execute(self, **kwargs) -> str:
        query = kwargs.get("query")
        max_results = kwargs.get("max_results", self.max_results)

        if not query:
            return "Error: query parameter is required"

        try:
            # 使用 DuckDuckGo HTML 搜索
            async with aiohttp.ClientSession() as session:
                url = "https://html.duckduckgo.com/html/"
                params = {"q": query}
                
                async with session.post(url, data=params, timeout=10) as response:
                    if response.status != 200:
                        return f"Error: Search failed with status {response.status}"
                    
                    html = await response.text()
                    
                    # 简单解析结果（实际应该使用 BeautifulSoup）
                    results = []
                    lines = html.split("\n")
                    
                    for i, line in enumerate(lines):
                        if 'class="result__title"' in line and len(results) < max_results:
                            # 提取标题和链接
                            title = "Result"
                            url = ""
                            
                            # 简单提取（生产环境应使用 HTML 解析器）
                            if 'href="' in line:
                                url_start = line.find('href="') + 6
                                url_end = line.find('"', url_start)
                                url = line[url_start:url_end]
                            
                            results.append(f"{len(results) + 1}. {url}")
                    
                    if not results:
                        return f"No results found for: {query}"
                    
                    return f"Search results for '{query}':\n\n" + "\n".join(results)
                    
        except asyncio.TimeoutError:
            return "Error: Search request timed out"
        except Exception as e:
            logger.error(f"Search error: {e}")
            return f"Error: Search failed - {e}"


class WebFetchTool(Tool):
    """网页获取工具"""

    @property
    def name(self) -> str:
        return "web_fetch"

    @property
    def description(self) -> str:
        return "Fetch content from a URL"

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "URL to fetch",
                },
                "max_length": {
                    "type": "integer",
                    "description": "Maximum content length in characters (default: 10000)",
                    "default": 10000,
                },
            },
            "required": ["url"],
        }

    async def execute(self, **kwargs) -> str:
        url = kwargs.get("url")
        max_length = kwargs.get("max_length", 10000)

        if not url:
            return "Error: url parameter is required"

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=15) as response:
                    if response.status != 200:
                        return f"Error: HTTP {response.status}"
                    
                    content = await response.text()
                    
                    # 截断内容
                    if len(content) > max_length:
                        content = content[:max_length] + f"\n\n[Content truncated at {max_length} characters]"
                    
                    return f"Content from {url}:\n\n{content}"
                    
        except asyncio.TimeoutError:
            return "Error: Request timed out"
        except Exception as e:
            logger.error(f"Fetch error: {e}")
            return f"Error: Failed to fetch URL - {e}"
