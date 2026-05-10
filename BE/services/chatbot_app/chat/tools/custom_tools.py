"""AI-6: Custom function-calling tools for the Chat Agent.

Provides web search (DuckDuckGo), date/time, and calculator tools
that are always available to the agent — regardless of RAG files.
"""

import datetime
import json
from typing import Optional

from langchain_core.tools import tool
from logs import logger


@tool
async def web_search(query: str, max_results: int = 5) -> str:
    """Search the web using DuckDuckGo and return top results.

    Use this when the user asks about current events, recent information,
    or anything that requires up-to-date web data.

    Args:
        query: The search query string.
        max_results: Maximum number of results to return (default 5).
    """
    try:
        from duckduckgo_search import DDGS

        results = []
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=max_results):
                results.append({
                    "title": r.get("title", ""),
                    "url": r.get("href", ""),
                    "snippet": r.get("body", ""),
                })

        if not results:
            return json.dumps({"status": "no_results", "query": query})

        return json.dumps({
            "status": "success",
            "query": query,
            "results": results,
        }, ensure_ascii=False)

    except ImportError:
        logger.warning("duckduckgo-search package not installed")
        return json.dumps({
            "status": "error",
            "error": "Web search is not available (duckduckgo-search not installed)",
        })
    except Exception as e:
        logger.error(f"Web search error: {e}")
        return json.dumps({"status": "error", "error": str(e)})


@tool
async def get_current_datetime(timezone: Optional[str] = None) -> str:
    """Get the current date, time, and day of the week.

    Use this when the user asks about the current time, today's date,
    or needs temporal information.

    Args:
        timezone: Optional timezone name (e.g. 'Asia/Ho_Chi_Minh'). Defaults to UTC.
    """
    try:
        import zoneinfo

        if timezone:
            try:
                tz = zoneinfo.ZoneInfo(timezone)
            except (KeyError, Exception):
                tz = datetime.timezone.utc
                timezone = "UTC (fallback — invalid timezone provided)"
        else:
            tz = datetime.timezone.utc
            timezone = "UTC"

        now = datetime.datetime.now(tz)
        return json.dumps({
            "status": "success",
            "datetime": now.isoformat(),
            "date": now.strftime("%Y-%m-%d"),
            "time": now.strftime("%H:%M:%S"),
            "day_of_week": now.strftime("%A"),
            "timezone": timezone,
        })
    except Exception as e:
        return json.dumps({"status": "error", "error": str(e)})


@tool
async def calculator(expression: str) -> str:
    """Evaluate a mathematical expression and return the result.

    Use this when the user asks you to calculate something, do math,
    or needs a numerical computation. Supports basic arithmetic,
    exponentiation, and common math functions.

    Args:
        expression: A mathematical expression to evaluate (e.g. '2 ** 32', '(15 + 7) * 3').
    """
    try:
        # Sanitize: only allow safe math characters
        import re
        safe_pattern = re.compile(r'^[\d\s\+\-\*\/\.\(\)\%\,\^eE]+$')
        clean_expr = expression.replace('^', '**')

        if not safe_pattern.match(clean_expr):
            return json.dumps({
                "status": "error",
                "error": "Expression contains disallowed characters. Only numbers and math operators are allowed.",
            })

        # Use numexpr if available, fallback to eval with restricted builtins
        try:
            import numexpr
            result = numexpr.evaluate(clean_expr).item()
        except ImportError:
            # Fallback: restricted eval
            result = eval(clean_expr, {"__builtins__": {}}, {})

        return json.dumps({
            "status": "success",
            "expression": expression,
            "result": str(result),
        })
    except Exception as e:
        return json.dumps({
            "status": "error",
            "expression": expression,
            "error": str(e),
        })


# ── Exported list for the agent ──────────────────────────────────────────────
CUSTOM_TOOLS = [web_search, get_current_datetime, calculator]
