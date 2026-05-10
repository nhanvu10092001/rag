"""AI-1: MCP Tools integration — wire llm-utils-mcp-io file I/O tools into the Chat Agent.

Uses the LangChainStructuredToolExporter to convert MCP tools into
LangChain StructuredTool instances that the LangGraph agent can call.
"""

from typing import List, Optional
from logs import logger

# Cached tools list — initialized once
_mcp_langchain_tools: Optional[List] = None


def get_mcp_langchain_tools() -> List:
    """Return LangChain-compatible tools exported from the MCP I/O package.

    The tools are lazily initialized on first call and cached for reuse.
    Only safe, read-only tools are exposed to the agent.

    Returns:
        List of LangChain StructuredTool instances.
    """
    global _mcp_langchain_tools

    if _mcp_langchain_tools is not None:
        return _mcp_langchain_tools

    try:
        from llm_utils_mcp import MCPServer, ServerConfig, LangChainStructuredToolExporter
        from llm_utils_mcp_io import (
            FileReadTool,
            DirectoryListTool,
            FileExistsTool,
            FileInfoTool,
            FindFilesTool,
        )

        # Create a lightweight MCP server (not actually serving — just for tool registry)
        config = ServerConfig(
            name="_mcp_io",
            description=" File I/O tools for the chat agent",
            version="1.0.0",
        )
        server = MCPServer(config)

        # Register safe, read-only tools only
        safe_tools = [
            FileReadTool(),
            DirectoryListTool(),
            FileExistsTool(),
            FileInfoTool(),
            FindFilesTool(),
        ]

        for tool in safe_tools:
            server.add_tool_sync(tool)

        # Export as LangChain tools
        exporter = LangChainStructuredToolExporter(server)
        lc_tools = exporter.export()

        _mcp_langchain_tools = lc_tools
        logger.info(f"MCP I/O tools loaded: {[t.name for t in lc_tools]}")
        return _mcp_langchain_tools

    except ImportError as e:
        logger.warning(f"MCP I/O packages not available: {e}")
        _mcp_langchain_tools = []
        return _mcp_langchain_tools
    except Exception as e:
        logger.error(f"Failed to initialize MCP I/O tools: {e}")
        _mcp_langchain_tools = []
        return _mcp_langchain_tools
