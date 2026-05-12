"""Built-in Web Search Plugin."""

import urllib.parse
import httpx
from services.chatbot_app.chat.plugins.manager import BasePlugin


class WebSearchPlugin(BasePlugin):
    name = "web_search"
    description = "Search the web for up-to-date information."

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
                            "description": "The search query (e.g., 'latest news', 'python docs')",
                        }
                    },
                    "required": ["query"],
                },
            }
        }

    async def execute(self, query: str) -> str:
        """Execute a simple Wikipedia/DuckDuckGo-lite search."""
        # Using a public free API for demonstration (DuckDuckGo HTML fallback)
        try:
            # We use Wikipedia's open API as a reliable fallback for factual search
            # in case `duckduckgo_search` is not installed.
            async with httpx.AsyncClient(timeout=10.0) as client:
                url = f"https://en.wikipedia.org/w/api.php?action=opensearch&search={urllib.parse.quote(query)}&limit=3&namespace=0&format=json"
                response = await client.get(url)
                if response.status_code == 200:
                    data = response.json()
                    if len(data) >= 3 and data[1]:
                        titles = data[1]
                        snippets = data[2]
                        links = data[3]
                        
                        results = []
                        for i in range(len(titles)):
                            results.append(f"Title: {titles[i]}\nSnippet: {snippets[i]}\nURL: {links[i]}")
                        
                        return "Found information:\n\n" + "\n\n".join(results)
                        
            return "No relevant information found on the web."
        except Exception as e:
            return f"Web search failed: {str(e)}"
