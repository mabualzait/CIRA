"""
LangGraph agent graph definition for CIRA.

Defines the agentic loop: the LLM reasons over compliance queries,
invokes tools as needed, and produces source-cited findings.
"""

from __future__ import annotations

from typing import Annotated, TypedDict

from langchain_core.messages import AnyMessage, HumanMessage, SystemMessage
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from cira.llm.provider import get_chat_model
from cira.llm.prompts import SYSTEM_PROMPT
from cira.tools import ALL_TOOLS
from cira.logging import get_logger

logger = get_logger(__name__)


# ── Agent State ───────────────────────────────────────────────
class AgentState(TypedDict):
    """State passed between nodes in the agent graph."""

    messages: Annotated[list[AnyMessage], add_messages]


# ── Graph Construction ────────────────────────────────────────
def build_graph() -> StateGraph:
    """
    Build and compile the CIRA agent graph.

    The graph follows a ReAct-style loop:
      1. The LLM reasons about the current state.
      2. If it decides to use a tool, the tool node executes.
      3. The result is fed back to the LLM.
      4. The loop continues until the LLM produces a final answer.

    Returns:
        A compiled LangGraph StateGraph.
    """
    llm = get_chat_model()

    # Bind tools to the model
    tools = ALL_TOOLS
    llm_with_tools = llm.bind_tools(tools)

    # Format tool descriptions for the system prompt
    tool_descriptions = "\n".join(
        f"- {t.name}: {t.description}" for t in tools
    )
    system_message = SystemMessage(
        content=SYSTEM_PROMPT.format(tools=tool_descriptions)
    )

    def agent_node(state: AgentState) -> dict:
        """LLM reasoning node — decides whether to use tools or respond."""
        messages = [system_message] + state["messages"]
        response = llm_with_tools.invoke(messages)
        return {"messages": [response]}

    def should_continue(state: AgentState) -> str:
        """Route to tool execution or end based on the LLM's response."""
        last_message = state["messages"][-1]
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            return "tools"
        return END

    # Build the graph
    graph = StateGraph(AgentState)

    # Add nodes
    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(tools))

    # Set entry point
    graph.set_entry_point("agent")

    # Add edges
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")

    logger.info("Agent graph built", tools=len(tools))
    return graph.compile()
