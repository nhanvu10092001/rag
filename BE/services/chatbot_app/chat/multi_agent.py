"""AI-2: Multi-agent workflow — Coordinator with Subagent Tools.

Uses the ``llm-utils-subagent`` package to create pluggable, stateless
subagents (Planner, Executor, Reviewer) and wires them into a LangGraph
coordinator via the SubagentRegistry.
"""

from typing import AsyncGenerator, Dict, Any
from langchain_core.messages import HumanMessage
from langgraph.prebuilt import create_react_agent
from logs import logger

from .agent import _create_llm
from rag_config import llm_utils_rag_config

from llm_utils_subagent import SubagentRegistry, prompts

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

# Override built-in prompts with -specific versions where needed
PLANNER_SYSTEM_PROMPT = prompts.PLANNER_PROMPT

EXECUTOR_SYSTEM_PROMPT = prompts.EXECUTOR_PROMPT

REVIEWER_SYSTEM_PROMPT = prompts.REVIEWER_PROMPT


# ── Wrapper Class ────────────────────────────────────────────────────────────

class MultiAgentWorkflow:
    """Entry point for the multi-agent pipeline using SubagentRegistry."""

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

        # ── 1. Build subagents via Registry ──────────────────────────────
        registry = SubagentRegistry()

        # Planner — simple LLM call, lower temperature for structured output
        planner_prompt = PLANNER_SYSTEM_PROMPT
        if custom_system_prompt:
            planner_prompt += f"\n\n## Custom Instructions\n{custom_system_prompt}"
        if uploaded_file_names:
            planner_prompt += f"\n\n## Available Documents\n{', '.join(uploaded_file_names)}"

        registry.create_simple(
            name="planner_agent",
            description="Create a step-by-step execution plan. Input: the user's query.",
            system_prompt=planner_prompt,
            llm=_create_llm(provider, model_name, api_key, temperature=0.4),
        )

        # Executor — ReAct with tools (RAG, web search, vision, etc.)
        executor_prompt = EXECUTOR_SYSTEM_PROMPT
        if conversation_summary:
            executor_prompt += f"\n\n## Previous Context\n{conversation_summary}"

        registry.create_react(
            name="executor_agent",
            description=(
                "Execute a plan using available tools. "
                "Input: the plan to follow, and optionally reviewer feedback."
            ),
            system_prompt=executor_prompt,
            llm=_create_llm(provider, model_name, api_key, temperature=temperature),
            tools=tools or [],
        )

        # Reviewer — simple LLM call, low temperature for consistent scoring
        registry.create_simple(
            name="reviewer_agent",
            description="Review a response against the plan. Input: the plan and the answer.",
            system_prompt=REVIEWER_SYSTEM_PROMPT,
            llm=_create_llm(provider, model_name, api_key, temperature=0.3),
        )

        # ── 2. Create Coordinator ────────────────────────────────────────
        main_llm = _create_llm(provider, model_name, api_key, temperature=0.2)
        coordinator_agent = create_react_agent(
            main_llm,
            tools=registry.as_tools(),
            state_modifier=COORDINATOR_SYSTEM_PROMPT,
        )

        # ── 3. Execute and Stream Events ─────────────────────────────────
        inputs = {"messages": [HumanMessage(content=message)]}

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
                chunk_content = event["data"]["chunk"].content
                if chunk_content and isinstance(chunk_content, str):
                    yield {"type": "content", "content": chunk_content}

        yield {"type": "end", "content": ""}


multi_agent_workflow = MultiAgentWorkflow()
