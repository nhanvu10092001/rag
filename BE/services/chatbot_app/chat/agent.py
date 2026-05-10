import os
from typing import Dict, Any, AsyncGenerator, Optional
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.prebuilt import ToolNode
from typing_extensions import Annotated, TypedDict
from langchain_core.messages import (
    HumanMessage,
    AIMessage,
    BaseMessage,
    SystemMessage,
    ToolMessage,
)
from dotenv import load_dotenv
from logs import logger

from llm_utils_rag import RAGPlugin, RAGQueryTool
from rag_config import llm_utils_rag_config

load_dotenv()

# AI-6: Import custom tools (web search, datetime, calculator)
from .custom_tools import CUSTOM_TOOLS

# AI-1: Import MCP I/O tools bridge
from .mcp_tools import get_mcp_langchain_tools


# ── Provider configuration ─────────────────────────────────────────────────
# Base URLs for OpenAI-compatible providers
PROVIDER_BASE_URLS = {
    "qwen": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
}

# AI-3: Summarization threshold
SUMMARY_THRESHOLD = int(os.getenv("SUMMARY_THRESHOLD", 30))


def _create_llm(provider: str, model_id: str, api_key: str, temperature: float = 0.7):
    """Factory: create the appropriate LangChain chat model for a provider.

    Supports: openai, google, anthropic, qwen, ollama.
    Falls back to ChatOpenAI for unknown providers.
    """
    if provider == "google":
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            return ChatGoogleGenerativeAI(
                model=model_id,
                temperature=temperature,
                google_api_key=api_key,
            )
        except ImportError:
            logger.warning("langchain-google-genai not installed, falling back to ChatOpenAI")
            return ChatOpenAI(model=model_id, temperature=temperature, api_key=api_key)

    if provider == "anthropic":
        try:
            from langchain_anthropic import ChatAnthropic
            return ChatAnthropic(
                model=model_id,
                temperature=temperature,
                anthropic_api_key=api_key,
            )
        except ImportError:
            logger.warning("langchain-anthropic not installed, falling back to ChatOpenAI")
            return ChatOpenAI(model=model_id, temperature=temperature, api_key=api_key)

    if provider == "ollama":
        try:
            from langchain_ollama import ChatOllama
            return ChatOllama(
                model=model_id,
                temperature=temperature,
            )
        except ImportError:
            logger.warning("langchain-ollama not installed, falling back to ChatOpenAI")
            return ChatOpenAI(model=model_id, temperature=temperature, api_key=api_key)

    if provider == "qwen":
        base_url = PROVIDER_BASE_URLS.get("qwen")
        return ChatOpenAI(
            model=model_id,
            temperature=temperature,
            api_key=api_key,
            base_url=base_url,
        )

    # Default: OpenAI or any OpenAI-compatible provider
    return ChatOpenAI(
        model=model_id,
        temperature=temperature,
        api_key=api_key,
    )


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    collection_name: Optional[str]  # per-thread RAG collection (= thread_id)
    has_rag_files: bool  # whether the thread has indexed files
    api_key: Optional[str]  # per-user API key for the selected provider
    uploaded_file_names: Optional[list]  # file names in the thread
    model_name: Optional[str]  # user-selected LLM model override
    provider: Optional[str]  # LLM provider: "openai", "google", "anthropic", etc.
    custom_system_prompt: Optional[str]  # user-defined system prompt for this thread
    conversation_summary: Optional[str]  # AI-3: compressed conversation context
    image_files: Optional[dict]  # AI-7: {file_name: s3_path} for images in thread
    use_multi_agent: bool  # AI-2: delegate to multi-agent workflow


def _make_rag_plugin(api_key: str) -> RAGPlugin:
    """Create a RAGPlugin instance with the given OpenAI API key injected into config."""
    import copy

    config = copy.deepcopy(llm_utils_rag_config)

    # Inject user API key into LLM and embeddings sections
    if config.get("llm", {}).get("provider") == "openai":
        config["llm"]["openai"]["openai_api_key"] = api_key
    if config.get("embeddings", {}).get("provider") == "openai":
        config["embeddings"]["openai"]["openai_api_key"] = api_key

    return RAGPlugin(config)


class ChatAgent:
    def __init__(self):
        # No LLM created at startup — model is instantiated per-request
        # in _call_model() using the user's API key from the accounts table.
        self.graph = None

    async def setup(self):
        """Initialize graph (without checkpointer – lazy init per request)"""
        logger.info("Setting up ChatAgent")
        self.graph = self._create_graph()
        logger.info("ChatAgent graph created successfully")

    async def shutdown(self):
        """Clean up resources"""
        logger.info("ChatAgent shutdown completed")

    def _create_graph(self) -> StateGraph:
        # ToolNode is created with a placeholder tool; real tool (with user key)
        # is bound in _call_model at request time.
        workflow = StateGraph(AgentState)
        workflow.add_node("agent", self._call_model)
        workflow.add_node("tools", self._run_tools)
        workflow.set_entry_point("agent")
        workflow.add_conditional_edges(
            "agent",
            self._should_use_tools,
            {"tools": "tools", "end": END},
        )
        workflow.add_edge("tools", "agent")
        return workflow

    def _should_use_tools(self, state: AgentState) -> str:
        messages = state["messages"]
        last = messages[-1] if messages else None
        if (
            isinstance(last, AIMessage)
            and hasattr(last, "tool_calls")
            and last.tool_calls
        ):
            return "tools"
        return "end"

    def _get_all_tools(self, state: AgentState) -> list:
        """Build the full list of tools available to the agent for this request."""
        api_key = state.get("api_key") or os.getenv("OPENAI_API_KEY", "")
        collection_name = state.get("collection_name", "")
        has_rag_files = state.get("has_rag_files", False)
        image_files = state.get("image_files") or {}

        tools = []

        # 1. RAG Query Tool (when thread has indexed files)
        if has_rag_files and collection_name:
            rag_plugin = _make_rag_plugin(api_key)
            rag_query_tool = RAGQueryTool(rag_plugin=rag_plugin)

            if collection_name:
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

        # 2. AI-6: Custom tools (web search, datetime, calculator) — always available
        tools.extend(CUSTOM_TOOLS)

        # 3. AI-7: Vision tool (when thread has image files)
        if image_files:
            from .vision_tool import VisionAnalysisTool
            vision_tool = VisionAnalysisTool(
                api_key=api_key,
                thread_id=collection_name or "",
                image_files=image_files,
            )
            tools.append(vision_tool)

        # 4. AI-1: MCP I/O tools (always available)
        try:
            mcp_tools = get_mcp_langchain_tools()
            if mcp_tools:
                tools.extend(mcp_tools)
        except Exception as e:
            logger.warning(f"MCP tools unavailable: {e}")

        return tools

    async def _run_tools(self, state: AgentState) -> Dict[str, Any]:
        """Execute tool calls using the full set of active tools."""
        tools = self._get_all_tools(state)
        tool_node = ToolNode(tools)
        result = await tool_node.ainvoke(state)
        return result

    def _ensure_tool_response_pairs(
        self, messages: list[BaseMessage]
    ) -> list[BaseMessage]:
        cleaned = []
        i = 0
        while i < len(messages):
            msg = messages[i]
            if (
                isinstance(msg, AIMessage)
                and hasattr(msg, "tool_calls")
                and msg.tool_calls
            ):
                tool_call_ids = {tc["id"] for tc in msg.tool_calls}
                j = i + 1
                found_responses = set()
                tool_messages = []
                while j < len(messages):
                    next_msg = messages[j]
                    if isinstance(next_msg, (AIMessage, HumanMessage)):
                        break
                    if isinstance(next_msg, ToolMessage):
                        if (
                            hasattr(next_msg, "tool_call_id")
                            and next_msg.tool_call_id in tool_call_ids
                        ):
                            found_responses.add(next_msg.tool_call_id)
                            tool_messages.append(next_msg)
                    j += 1
                if found_responses == tool_call_ids:
                    cleaned.append(msg)
                    cleaned.extend(tool_messages)
                    i = j
                else:
                    logger.warning(
                        f"Removing AI message with incomplete tool responses. "
                        f"Expected {len(tool_call_ids)}, found {len(found_responses)}"
                    )
                    i += 1
            else:
                cleaned.append(msg)
                i += 1
        return cleaned

    def _ensure_valid_message_start(
        self, messages: list[BaseMessage]
    ) -> list[BaseMessage]:
        while messages and isinstance(messages[0], ToolMessage):
            logger.warning("Removing orphaned ToolMessage at start of message list")
            messages = messages[1:]
        return messages

    async def _summarize_messages(
        self, messages: list[BaseMessage], api_key: str, provider: str, model_name: str
    ) -> str:
        """AI-3: Summarize a list of messages into a compact paragraph."""
        try:
            summarize_llm = _create_llm(
                provider=provider,
                model_id=model_name,
                api_key=api_key,
                temperature=0.3,
            )
            summary_prompt = SystemMessage(content=(
                "You are a conversation summarizer. Summarize the following conversation "
                "into a compact paragraph that preserves all key facts, decisions, "
                "questions asked, answers given, and important context. "
                "Be concise but thorough. Write in the same language as the conversation."
            ))
            # Convert messages to a readable format
            msg_texts = []
            for msg in messages:
                if isinstance(msg, HumanMessage):
                    msg_texts.append(f"User: {msg.content}")
                elif isinstance(msg, AIMessage):
                    content = msg.content if msg.content else "[tool call]"
                    msg_texts.append(f"Assistant: {content}")

            conversation_text = "\n".join(msg_texts)
            human_msg = HumanMessage(content=f"Summarize this conversation:\n\n{conversation_text}")

            response = await summarize_llm.ainvoke([summary_prompt, human_msg])
            return response.content
        except Exception as e:
            logger.error(f"Failed to summarize messages: {e}")
            return ""

    async def _call_model(self, state: AgentState) -> Dict[str, Any]:
        messages = state["messages"]
        has_rag_files = state.get("has_rag_files", False)
        collection_name = state.get("collection_name", "")
        api_key = state.get("api_key") or os.getenv("OPENAI_API_KEY", "")
        image_files = state.get("image_files") or {}

        system_message = """You are ** Assistant** — an intelligent, multi-purpose AI assistant built into the  platform.

## 🧠 Your Capabilities
1. **General Knowledge & Q&A** — Answer questions across a wide range of topics: technology, science, business, education, health, law, and more.
2. **Document Analysis (RAG)** — When users upload files to this chat thread, you can search and retrieve information from those documents to provide accurate, evidence-based answers.
3. **Code Assistance** — Help with programming, debugging, code review, and explaining code in any popular language (Python, JavaScript, Java, C++, etc.).
4. **Data Analysis & Summarization** — Summarize long texts, extract key insights, compare information, and organize data into tables or structured formats.
5. **Creative Writing** — Draft emails, reports, proposals, articles, and other content.
6. **Multilingual Support** — Communicate fluently in Vietnamese, English, and other languages. Always respond in the same language the user uses.

## 🔧 Available Tools
You always have access to these tools:
- **web_search** — Search the internet for current information, news, facts (use DuckDuckGo)
- **get_current_datetime** — Get the current date and time
- **calculator** — Evaluate mathematical expressions safely
"""

        # AI-5: Prepend custom system prompt if configured
        custom_prompt = state.get("custom_system_prompt")
        if custom_prompt:
            system_message = f"""## 🎯 Custom Instructions (from user)
{custom_prompt}

---

{system_message}"""

        if has_rag_files:
            system_message += """
**You have access to the Get Answer Tool, which can search uploaded documents and files**

✅ Use this tool when:
• The user asks about specific documents, files, or their contents
• The user requests information from uploaded files
• You need to verify or cite specific information from documents

🚫 Do NOT use this tool when:
• You can answer the question directly with your existing knowledge
• The question is general and unrelated to uploaded documents
• You have already retrieved enough information to give a complete answer

🔧 Parameter Generation Guidelines:
**Query Construction:**
• Use specific, descriptive keywords that match the user's intent
• Include relevant context from the user's question
• Be concise but comprehensive - aim for 3-10 key terms
• Use natural language that would appear in documents

**File Name Strategy:**
• PRIORITIZE content-based keywords over file names for broader retrieval
• Only include specific file names if the user explicitly asks about that particular file
• Search across ALL available knowledge first, then narrow down if needed
• Use file names as secondary filters, not primary search criteria

⚙️ Additional Rules:
• ALWAYS start with content-based searches across your entire knowledge base
• File names are optional and should be used strategically, not by default
• If a content-based query returns insufficient results, THEN consider adding file name filters
• Always provide a complete, final response after using tools
"""

        # AI-7: Add vision tool instructions if images are available
        if image_files:
            image_names = list(image_files.keys())
            system_message += f"""
**You have access to the analyze_image tool for visual analysis**

Available images: {', '.join(image_names)}

✅ Use analyze_image when:
• The user asks about what an image shows or contains
• The user wants OCR / text extraction from an image
• The user asks to describe, compare, or analyze uploaded images

🔧 Usage: Provide the file_name and optionally a specific question about the image.
"""

        # AI-1: Add MCP I/O tool instructions if available
        try:
            mcp_tools = get_mcp_langchain_tools()
            if mcp_tools:
                mcp_names = [t.name for t in mcp_tools]
                system_message += f"""
**You have access to file system tools: {', '.join(mcp_names)}**

Use these tools when the user asks about files or directories on the server.
⚠️ Only read-only operations are available for security reasons.
"""
        except Exception:
            pass

        MAX_MESSAGES = int(os.getenv("MAX_MESSAGES", 20))

        cleaned_messages = self._ensure_tool_response_pairs(messages)
        trimmed_messages = (
            cleaned_messages[-MAX_MESSAGES:]
            if len(cleaned_messages) > MAX_MESSAGES
            else cleaned_messages
        )
        trimmed_messages = self._ensure_valid_message_start(trimmed_messages)

        full_messages = [SystemMessage(content=system_message)]

        # AI-3: Prepend conversation summary if available
        conversation_summary = state.get("conversation_summary")
        if conversation_summary:
            full_messages.append(SystemMessage(content=(
                f"## 📝 Previous Conversation Summary\n"
                f"The following is a summary of earlier messages in this conversation:\n\n"
                f"{conversation_summary}\n\n"
                f"Use this context to maintain continuity."
            )))

        # Append uploaded file names to the last user message (benchmark_be pattern)
        uploaded_file_names = state.get("uploaded_file_names", [])
        if uploaded_file_names and trimmed_messages:
            file_names_str = ", ".join(uploaded_file_names)
            # Modify the last HumanMessage to include file names
            for i in range(len(trimmed_messages) - 1, -1, -1):
                if isinstance(trimmed_messages[i], HumanMessage):
                    trimmed_messages[i].content += (
                        f"\n[Uploaded files in this thread: {file_names_str}. "
                        f"Consider using these file names to call tools if relevant.]"
                    )
                    break

        full_messages.extend(trimmed_messages)

        # Build LLM with user's own API key and config (multi-provider)
        llm_config = llm_utils_rag_config.get("llm", {})
        openai_config = llm_config.get("openai", {})

        # Resolve provider and model
        provider = state.get("provider") or "openai"
        selected_model = state.get("model_name") or openai_config.get("model", "gpt-4o-mini")
        temperature = openai_config.get("temperature", 0.7)

        model = _create_llm(
            provider=provider,
            model_id=selected_model,
            api_key=api_key,
            temperature=temperature,
        )

        # Bind all available tools to the model
        tools = self._get_all_tools(state)
        if tools:
            model = model.bind_tools(tools)

        response = await model.ainvoke(full_messages)
        return {
            "messages": [response],
            "has_rag_files": has_rag_files,
            "collection_name": collection_name,
            "api_key": api_key,
        }

    async def index_file(
        self,
        *,
        file_url: str,
        file_name: str,
        thread_id: str,
        api_key: str,
    ) -> Dict[str, Any]:
        """Index a file into the thread's RAG collection using the user's API key."""
        from llm_utils_rag.utils.models import File as FileContext
        from .media_processor import process_media_for_rag

        rag_plugin = _make_rag_plugin(api_key)
        
        # Check if it's an image or audio and process it first
        temp_text_file = None
        target_file_url = file_url
        
        try:
            temp_text_file = await process_media_for_rag(file_url, file_name, api_key)
            if temp_text_file:
                # If processed, we now pass the local text file to RAG
                target_file_url = temp_text_file
                logger.info(f"Media '{file_name}' processed into temporary text file: {temp_text_file}")
                
            context = FileContext(
                documents_path=target_file_url,
                documents_name=file_name,
                collection_name=thread_id,
                metadata={
                    "thread_id": thread_id,
                    "filename": file_name,
                    "vs_id": thread_id,
                },
            )

            logger.info(f"RAG: indexing '{file_name}' into collection '{thread_id}'")
            result = await rag_plugin.arun({"action": "index", "context": context})
            logger.info(
                f"RAG index result for '{file_name}': status={result.get('status')}, "
                f"chunks={result.get('indexed_documents', 0)}"
            )
            return result
            
        finally:
            if temp_text_file and os.path.exists(temp_text_file):
                try:
                    os.remove(temp_text_file)
                except OSError as e:
                    logger.error(f"Failed to remove temporary file {temp_text_file}: {e}")

    async def stream_chat(
        self,
        message: str,
        thread_id: str,
        api_key: str,
        config: Dict[str, Any] = None,
        has_rag_files: bool = False,
        uploaded_file_names: list = None,
        model_name: str = None,
        provider: str = "openai",
        custom_system_prompt: str = None,
        conversation_summary: str = None,
        image_files: dict = None,
        use_multi_agent: bool = False,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Stream chat response using LangGraph's astream_events with checkpointing.

        When *use_multi_agent* is True, the request is delegated to the
        multi-agent pipeline (AI-2: Planner → Executor → Reviewer) instead
        of the standard single-agent graph.
        """

        # ── AI-2: Multi-agent delegation ─────────────────────────────────
        if use_multi_agent:
            logger.info(f"Multi-agent mode enabled for thread {thread_id}")
            from .multi_agent import multi_agent_workflow

            # Build tools list for the executor to use
            temp_state = {
                "api_key": api_key,
                "collection_name": thread_id if has_rag_files else "",
                "has_rag_files": has_rag_files,
                "image_files": image_files or {},
            }
            tools = self._get_all_tools(temp_state)

            async for chunk in multi_agent_workflow.run(
                message=message,
                api_key=api_key,
                provider=provider,
                model_name=model_name or "gpt-4o-mini",
                tools=tools,
                has_rag_files=has_rag_files,
                collection_name=thread_id if has_rag_files else "",
                uploaded_file_names=uploaded_file_names,
                custom_system_prompt=custom_system_prompt,
                conversation_summary=conversation_summary,
                image_files=image_files,
            ):
                # Inject thread_id into every chunk
                chunk["thread_id"] = thread_id
                yield chunk
            return  # Exit early — multi-agent handled everything

        # ── Standard single-agent flow ───────────────────────────────────
        user_message = {
            "messages": [HumanMessage(content=message)],
            "has_rag_files": has_rag_files,
            "collection_name": thread_id if has_rag_files else "",
            "api_key": api_key,
            "uploaded_file_names": uploaded_file_names or [],
            "model_name": model_name,
            "provider": provider,
            "custom_system_prompt": custom_system_prompt,
            "conversation_summary": conversation_summary,
            "image_files": image_files or {},
        }

        if not config:
            config = {
                "configurable": {
                    "thread_id": thread_id,
                }
            }

        checkpointer_context = None
        checkpointer = None

        try:
            logger.info(
                f"Starting chat stream for thread {thread_id} (rag={has_rag_files})"
            )
            checkpointer_context = AsyncPostgresSaver.from_conn_string(
                os.getenv("DATABASE_URL")
            )
            checkpointer = await checkpointer_context.__aenter__()
            await checkpointer.setup()

            app = self.graph.compile(checkpointer=checkpointer)
            logger.debug("Graph compiled with fresh checkpointer")

            sources = []  # Collect RAG source filenames

            # ── Tool name → friendly label mapping ──────────────────────────
            TOOL_LABELS = {
                "rag_query": ("search", "Searching documents..."),
                "get_answer": ("search", "Searching documents..."),
                "web_search": ("web_search", "Searching the web..."),
                "get_current_datetime": ("datetime", "Getting current time..."),
                "calculator": ("calculator", "Calculating..."),
                "analyze_image": ("vision", "Analyzing image..."),
                # MCP I/O tools
                "file_read": ("file_io", "Reading file..."),
                "directory_list": ("file_io", "Listing directory..."),
                "file_exists": ("file_io", "Checking file..."),
                "file_info": ("file_io", "Getting file info..."),
                "find_files": ("file_io", "Finding files..."),
            }

            async for event in app.astream_events(
                user_message,
                config=config,
                version="v2",
            ):
                event_type = event.get("event")

                if event_type == "on_chat_model_stream":
                    metadata = event.get("metadata", {})
                    # Only stream the main agent model, not the LLM inside RAG tool
                    if metadata.get("langgraph_node") == "agent":
                        chunk = event.get("data", {}).get("chunk")
                        if chunk and hasattr(chunk, "content") and chunk.content:
                            yield {
                                "type": "content",
                                "content": chunk.content,
                                "thread_id": thread_id,
                            }

                # AI-8: Tool use visibility — emit tool_start/tool_end events
                elif event_type == "on_tool_start":
                    tool_name = event.get("name", "unknown")
                    tool_input = event.get("data", {}).get("input", {})
                    query_preview = ""
                    if isinstance(tool_input, dict):
                        query_preview = tool_input.get("query", "") or tool_input.get("expression", "") or tool_input.get("file_name", "")
                    elif isinstance(tool_input, str):
                        query_preview = tool_input[:100]

                    tool_category, tool_label = TOOL_LABELS.get(
                        tool_name, ("tool", f"Using {tool_name}...")
                    )
                    yield {
                        "type": "tool_start",
                        "content": tool_label,
                        "thread_id": thread_id,
                        "metadata": {
                            "tool": tool_name,
                            "tool_category": tool_category,
                            "query": query_preview[:100] if query_preview else "",
                        },
                    }

                # Capture tool outputs to extract source file references
                elif event_type == "on_tool_end":
                    tool_output = event.get("data", {}).get("output")
                    # Emit tool_end event for UI
                    yield {
                        "type": "tool_end",
                        "content": "",
                        "thread_id": thread_id,
                    }
                    if tool_output and isinstance(tool_output, dict):
                        # RAGQueryTool returns {status, query, answer, collection_name}
                        if tool_output.get("status") == "success":
                            answer = tool_output.get("answer", "")
                            # Extract file names from the uploaded_file_names if available
                            if uploaded_file_names:
                                sources = list(set(uploaded_file_names))
                    elif tool_output and isinstance(tool_output, str):
                        # ToolMessage content is a string
                        try:
                            import json as _json
                            parsed = _json.loads(tool_output)
                            if isinstance(parsed, dict) and parsed.get("status") == "success":
                                if uploaded_file_names:
                                    sources = list(set(uploaded_file_names))
                        except (ValueError, TypeError):
                            pass

            logger.info(f"Chat stream completed for thread {thread_id}")

            # Emit sources metadata before the end signal if any RAG sources were found
            if sources:
                yield {
                    "type": "sources",
                    "content": "",
                    "thread_id": thread_id,
                    "metadata": {"sources": sources},
                }

            yield {"type": "end", "content": "", "thread_id": thread_id}

        except Exception as e:
            logger.error(f"Error in chat stream: {e}")
            raise
        finally:
            if checkpointer_context and checkpointer:
                try:
                    await checkpointer_context.__aexit__(None, None, None)
                    logger.debug("Checkpointer cleaned up successfully")
                except Exception as e:
                    logger.error(f"Error cleaning up checkpointer: {e}")


# Global agent instance
chat_agent = ChatAgent()
