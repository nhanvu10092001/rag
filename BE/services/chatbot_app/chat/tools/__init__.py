"""Chat Tools — consolidated tool loader for the agent.

Gathers all available tools (RAG, custom, vision, MCP) into a single
list that can be passed to the agent or multi-agent coordinator.
"""

import os
from typing import Dict, List, Optional

from logs import logger

from .custom_tools import CUSTOM_TOOLS
from .mcp_tools import get_mcp_langchain_tools
from .vision_tool import VisionAnalysisTool
from ..plugins.manager import plugin_manager
from langchain_core.tools import StructuredTool


def get_all_tools(
    *,
    api_key: str = "",
    collection_name: str = "",
    has_rag_files: bool = False,
    image_files: Optional[Dict[str, str]] = None,
    rag_plugin=None,
) -> List:
    """Build the complete tool list for a chat request.

    Args:
        api_key: User's API key (for vision tool).
        collection_name: RAG collection name (= thread_id).
        has_rag_files: Whether the thread has indexed RAG files.
        image_files: Dict of ``{file_name: s3_path}`` for image files.
        rag_plugin: Pre-configured RAGPlugin instance.

    Returns:
        List of LangChain-compatible tools.
    """
    tools: List = []

    # 1. RAG Query Tool (when thread has indexed files)
    if has_rag_files and collection_name:
        try:
            from llm_utils_rag import RAGPlugin, RAGQueryTool

            if rag_plugin is None:
                from rag_config import llm_utils_rag_config

                rag_plugin = RAGPlugin(llm_utils_rag_config)

            rag_query_tool = RAGQueryTool(rag_plugin=rag_plugin)

            # Scope the tool to this thread's collection
            original_arun = rag_query_tool._arun

            async def scoped_arun(
                query,
                collection_name=collection_name,
                vs_id=None,
                file_name="",
                **kwargs,
            ):
                return await original_arun(
                    query=query,
                    collection_name=collection_name,
                    vs_id=[collection_name],
                    file_name=file_name,
                    **kwargs,
                )

            rag_query_tool._arun = scoped_arun
            tools.append(rag_query_tool)
            logger.debug(f"RAG tool loaded for collection '{collection_name}'")

        except ImportError:
            logger.warning("llm_utils_rag not available — RAG tool disabled")
        except Exception as e:
            logger.error(f"Failed to create RAG tool: {e}")

    # 2. Custom tools (web search, datetime, calculator) — always available
    tools.extend(CUSTOM_TOOLS)

    # 3. Vision tool (when thread has image files)
    if image_files:
        vision_tool = VisionAnalysisTool(
            api_key=api_key,
            thread_id=collection_name or "",
            image_files=image_files,
        )
        tools.append(vision_tool)

    # 4. MCP I/O tools
    try:
        mcp_tools = get_mcp_langchain_tools()
        if mcp_tools:
            tools.extend(mcp_tools)
    except Exception as e:
        logger.warning(f"MCP tools unavailable: {e}")

    # 5. INT-7: Dynamic Plugins
    try:
        for plugin in plugin_manager.plugins.values():
            schema = plugin.get_tool_schema()
            func_name = schema["function"]["name"]
            func_desc = schema["function"]["description"]
            
            # Create a wrapper function that calls plugin.execute
            # Since LangChain's Tool needs a static schema, we define a generic async wrapper
            async def plugin_wrapper(*args, _plugin=plugin, **kwargs):
                return await _plugin.execute(**kwargs)
                
            plugin_tool = StructuredTool.from_function(
                coroutine=plugin_wrapper,
                name=func_name,
                description=func_desc,
            )
            tools.append(plugin_tool)
    except Exception as e:
        logger.error(f"Failed to load dynamic plugins: {e}")

    logger.debug(f"Total tools loaded: {len(tools)}")
    return tools
