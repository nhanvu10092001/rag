"""INT-6: Agentic RAG — Query Router.

Analyzes the user's message intent to decide whether to perform
RAG retrieval, and if so, what strategy to use (search vs summarize).
"""

import json
from typing import Dict, Any

from logs import logger


class RagRouter:
    """Classifies user queries to optimize RAG retrieval."""

    @staticmethod
    async def classify_intent(message: str, api_key: str, provider: str = "openai") -> str:
        """Classify the user's intent to decide the RAG strategy.

        Returns one of: 'bypass', 'search', 'summarize'
        """
        # For simple implementations or missing API keys, default to search
        if not api_key and provider not in ("ollama", "huggingface", "lmstudio", "vllm"):
            return "search"

        system_prompt = """You are a retrieval query router. 
Classify the user's message into one of these categories:
1. "bypass": The message is a greeting, general conversation, or a question that does NOT require searching the uploaded documents (e.g., "Hi", "Write a python script", "What is 2+2").
2. "summarize": The user wants a broad overview, summary, or extraction of large parts of the document (e.g., "Summarize the report", "What are the main points?", "List all features").
3. "search": The user is asking a specific factual question that requires looking up details in the document (e.g., "What is the revenue in Q3?", "How does the pricing work?").

Output ONLY a JSON object with a single key "strategy" and value as the chosen category.
Example: {"strategy": "bypass"}"""

        try:
            if provider == "openai":
                import openai
                client = openai.AsyncOpenAI(api_key=api_key)
                response = await client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": message}
                    ],
                    temperature=0,
                    response_format={"type": "json_object"},
                    max_tokens=20,
                )
                
                result = json.loads(response.choices[0].message.content)
                strategy = result.get("strategy", "search").lower()
                
                if strategy not in ("bypass", "search", "summarize"):
                    strategy = "search"
                    
                logger.info(f"Agentic RAG routing: '{message[:30]}...' -> {strategy}")
                return strategy
                
            else:
                # For non-OpenAI providers, just fallback to search for now to keep it simple,
                # or implement a fast prompt classification if needed.
                return "search"
                
        except Exception as e:
            logger.warning(f"RAG routing failed, falling back to search: {e}")
            return "search"

rag_router = RagRouter()
