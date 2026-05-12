"""INT-7: Plugin System Manager (MCP-inspired).

Manages external tools (plugins) that the LLM can use autonomously.
"""

import os
import importlib
import inspect
from typing import Dict, Any, List

from logs import logger


class BasePlugin:
    """Base class for all  plugins."""

    name: str = "base_plugin"
    description: str = "Base plugin description"
    
    def get_tool_schema(self) -> dict:
        """Return the OpenAI/Anthropic compatible tool schema."""
        raise NotImplementedError

    async def execute(self, **kwargs) -> Any:
        """Execute the tool logic."""
        raise NotImplementedError


class PluginManager:
    """Discovers, loads, and executes plugins."""

    def __init__(self):
        self.plugins: Dict[str, BasePlugin] = {}
        self._load_builtins()

    def _load_builtins(self):
        """Load plugins from the builtins directory."""
        builtins_dir = os.path.join(os.path.dirname(__file__), "builtins")
        if not os.path.exists(builtins_dir):
            return

        for filename in os.listdir(builtins_dir):
            if filename.endswith(".py") and not filename.startswith("__"):
                module_name = f"services.chatbot_app.chat.plugins.builtins.{filename[:-3]}"
                try:
                    module = importlib.import_module(module_name)
                    for name, obj in inspect.getmembers(module, inspect.isclass):
                        if issubclass(obj, BasePlugin) and obj is not BasePlugin:
                            plugin_instance = obj()
                            self.plugins[plugin_instance.name] = plugin_instance
                            logger.info(f"Loaded plugin: {plugin_instance.name}")
                except Exception as e:
                    logger.error(f"Failed to load plugin {module_name}: {e}")

    def get_all_schemas(self) -> List[dict]:
        """Get tool schemas for all loaded plugins."""
        return [p.get_tool_schema() for p in self.plugins.values()]

    async def execute_tool(self, name: str, kwargs: dict) -> str:
        """Execute a tool by name and return the stringified result."""
        if name not in self.plugins:
            return f"Error: Tool '{name}' not found."
            
        try:
            plugin = self.plugins[name]
            result = await plugin.execute(**kwargs)
            return str(result)
        except Exception as e:
            logger.error(f"Plugin execution error ({name}): {e}", exc_info=True)
            return f"Error executing tool: {str(e)}"

plugin_manager = PluginManager()
