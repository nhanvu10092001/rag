"""AI-2: Multi-agent workflow — Coordinator with Subagent Tools.

Refactored to use the LangChain "Subagents" pattern:
- The Main Agent (Coordinator) is a ReAct agent.
- The Planner, Executor, and Reviewer are implemented as asynchronous tools
  that internally invoke their respective LLMs / Subgraphs.
"""

import json
from typing import AsyncGenerator, Dict, Any, List, Optional
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent
from logs import logger

from .agent import _create_llm
from rag_config import llm_utils_rag_config

# ── Constants ────────────────────────────────────────────────────────────────
MAX_REVISION_ROUNDS = 2

# ── System Prompts ───────────────────────────────────────────────────────────
COORDINATOR_SYSTEM_PROMPT = """You are the **Coordinator Agent** in the  multi-agent system.
Your job is to handle complex user queries by delegating to specialized subagents.

## Workflow Rules
You MUST follow this exact sequence for every request:
1. First, call the `planner_agent` to break down the user's query into a numbered plan.
2. Second, call the `executor_agent` and pass it the exact plan.
3. Third, call the `reviewer_agent` to validate the executor's response.
4. If the reviewer approves, output the exact response to the user.
5. If the reviewer finds issues, call the `executor_agent` again, passing both the plan AND the reviewer's feedback. You can do this up to 2 times.

Never try to answer the query yourself. Always delegate to the subagents in order.
"""

PLANNER_SYSTEM_PROMPT = """You are a **Planning Agent**.
Take the user's request and produce a clear, numbered action plan (2-6 steps).
Output ONLY the numbered plan."""

EXECUTOR_SYSTEM_PROMPT = """You are an **Execution Agent**.
Follow the provided plan step by step. Use your available tools if needed.
Synthesize findings into a comprehensive, markdown-formatted response."""

REVIEWER_SYSTEM_PROMPT = """You are a **Review Agent**.
Evaluate the response against the plan.

Respond ONLY with JSON:
```json
{
  "approved": true/false,
  "score": 1-10,
  "feedback": "Brief explanation",
  "missing": ["missing points"],
  "suggestions": ["improvements"]
}
```
"""

# ── Wrapper Class ────────────────────────────────────────────────────────────

class MultiAgentWorkflow:
    """Entry point for the backend API using Subagents as Tools."""
    
    def __init__(self):
        pass

    async def run(
        self,
        *,
        message: str,
        api_key: str,
        provider: str = "openai",
        model_name: str = "gpt-4o-mini",
        tools: list = None,
        has_rag_files: bool = False,
        collection_name: str = "",
        uploaded_file_names: list = None,
        custom_system_prompt: str = None,
        conversation_summary: str = None,
        image_files: dict = None,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        
        llm_config = llm_utils_rag_config.get("llm", {})
        openai_config = llm_config.get("openai", {})
        temperature = openai_config.get("temperature", 0.7)

        # ── 1. Define Subagent Tools ─────────────────────────────────────────
        
        @tool("planner_agent", description="Create a step-by-step execution plan. Input: the user's query.")
        async def planner_agent(query: str) -> str:
            llm = _create_llm(provider=provider, model_id=model_name, api_key=api_key, temperature=0.4)
            msgs = [SystemMessage(content=PLANNER_SYSTEM_PROMPT)]
            if custom_system_prompt:
                msgs.append(SystemMessage(content=f"Custom instructions: {custom_system_prompt}"))
            if uploaded_file_names:
                msgs.append(SystemMessage(content=f"Available documents: {', '.join(uploaded_file_names)}"))
            msgs.append(HumanMessage(content=query))
            response = await llm.ainvoke(msgs)
            return response.content

        @tool("executor_agent", description="Execute a plan. Input: the plan to follow, and optionally any feedback from the reviewer if this is a revision.")
        async def executor_agent(plan: str, reviewer_feedback: str = "") -> str:
            llm = _create_llm(provider=provider, model_id=model_name, api_key=api_key, temperature=temperature)
            
            # The executor itself is a ReAct agent equipped with the actual tools (RAG, web search, etc.)
            executor = create_react_agent(llm, tools=tools or [])
            
            prompt = f"## Plan to Follow\n{plan}"
            if reviewer_feedback:
                prompt += f"\n\n## Reviewer Feedback to Address\n{reviewer_feedback}"
                
            msgs = [SystemMessage(content=EXECUTOR_SYSTEM_PROMPT)]
            if conversation_summary:
                msgs.append(SystemMessage(content=f"Previous Context: {conversation_summary}"))
            msgs.append(HumanMessage(content=prompt))
            
            result = await executor.ainvoke({"messages": msgs})
            return result["messages"][-1].content

        @tool("reviewer_agent", description="Review a response. Input: the original plan, and the executor's answer.")
        async def reviewer_agent(plan: str, answer: str) -> str:
            llm = _create_llm(provider=provider, model_id=model_name, api_key=api_key, temperature=0.3)
            msgs = [
                SystemMessage(content=REVIEWER_SYSTEM_PROMPT),
                HumanMessage(content=f"## Plan\n{plan}\n\n## Response\n{answer}")
            ]
            response = await llm.ainvoke(msgs)
            return response.content

        # ── 2. Create the Coordinator Agent ──────────────────────────────────
        
        main_llm = _create_llm(provider=provider, model_id=model_name, api_key=api_key, temperature=0.2)
        coordinator_tools = [planner_agent, executor_agent, reviewer_agent]
        
        coordinator_agent = create_react_agent(
            main_llm, 
            tools=coordinator_tools, 
            state_modifier=COORDINATOR_SYSTEM_PROMPT
        )

        # ── 3. Execute and Stream Events ─────────────────────────────────────
        
        inputs = {"messages": [HumanMessage(content=message)]}
        
        # We use astream_events to intercept tool calls and map them to UI phases
        final_message_chunks = []
        
        async for event in coordinator_agent.astream_events(inputs, version="v2"):
            event_type = event["event"]
            name = event.get("name", "")
            
            # Map subagent tool calls to UI phase indicators
            if event_type == "on_tool_start":
                if name == "planner_agent":
                    yield {"type": "agent_phase_start", "content": "🧠 Planning...", "metadata": {"phase": "planner"}}
                elif name == "executor_agent":
                    yield {"type": "agent_phase_start", "content": "⚡ Executing...", "metadata": {"phase": "executor"}}
                elif name == "reviewer_agent":
                    yield {"type": "agent_phase_start", "content": "🔍 Reviewing...", "metadata": {"phase": "reviewer"}}
                    
            elif event_type == "on_tool_end":
                if name in ["planner_agent", "executor_agent", "reviewer_agent"]:
                    yield {"type": "agent_phase_end", "content": ""}
                    
            elif event_type == "on_chat_model_stream":
                # The coordinator LLM stream
                chunk_content = event["data"]["chunk"].content
                if chunk_content and isinstance(chunk_content, str):
                    # Only stream content if we are not currently calling a tool
                    # Actually, the coordinator's final message will be streamed here
                    yield {"type": "content", "content": chunk_content}

        yield {"type": "end", "content": ""}

multi_agent_workflow = MultiAgentWorkflow()
