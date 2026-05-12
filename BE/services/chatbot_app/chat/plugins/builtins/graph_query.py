"""Built-in Knowledge Graph Query Plugin."""

from services.chatbot_app.chat.plugins.manager import BasePlugin
from services.chatbot_app.chat.graph_service import graph_service


class GraphQueryPlugin(BasePlugin):
    name = "graph_query"
    description = "Query the Neo4j Knowledge Graph using Cypher."

    def get_tool_schema(self) -> dict:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "A valid Neo4j Cypher query to run against the graph.",
                        }
                    },
                    "required": ["query"],
                },
            }
        }

    async def execute(self, query: str) -> str:
        """Execute a Cypher query using the GraphService."""
        return await graph_service.query_graph(query)
