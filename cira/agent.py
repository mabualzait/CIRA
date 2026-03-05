"""
CIRAAgent — the main public interface for the CIRA system.

Provides a high-level API for running compliance tasks programmatically.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from langchain_core.messages import HumanMessage

from cira.config import settings
from cira.graph import build_graph
from cira.tools.audit_logger import log_audit_event
from cira.logging import get_logger, setup_logging

logger = get_logger(__name__)


@dataclass
class CIRAResult:
    """Structured result from a CIRA agent run."""

    findings: str = ""
    risk_ratings: dict[str, str] = field(default_factory=dict)
    audit_trail: list[dict] = field(default_factory=list)
    report: str = ""
    raw_messages: list[Any] = field(default_factory=list)

    @property
    def success(self) -> bool:
        return bool(self.findings)


class CIRAAgent:
    """
    High-level interface for running compliance analysis tasks.

    Usage:
        from cira import CIRAAgent

        agent = CIRAAgent()
        result = agent.run(
            task="gap_analysis",
            input={
                "document": "path/to/policy.pdf",
                "framework": "ISO_27001",
                "scope": "information_security",
            },
        )
        print(result.findings)
    """

    def __init__(self) -> None:
        """Initialize the CIRA agent."""
        setup_logging()
        settings.ensure_directories()
        self._graph = build_graph()
        logger.info("CIRAAgent initialized", provider=settings.llm_provider.value)

    def run(
        self,
        task: str,
        input: dict[str, Any],
    ) -> CIRAResult:
        """
        Run a compliance analysis task.

        Args:
            task: The task type (e.g. gap_analysis, vendor_risk_score).
            input: Task-specific input parameters.

        Returns:
            A CIRAResult with findings, risk ratings, and audit trail.
        """
        logger.info("Starting task", task=task, input_keys=list(input.keys()))

        # Build the user message from the task and input
        user_message = self._build_message(task, input)

        log_audit_event(
            action=f"task_started:{task}",
            detail=f"Task '{task}' started with input keys: {list(input.keys())}",
            confidence="HIGH",
            input_summary=user_message[:500],
        )

        # Run the agent graph
        result_state = self._graph.invoke(
            {"messages": [HumanMessage(content=user_message)]}
        )

        # Extract the final response
        messages = result_state.get("messages", [])
        final_message = messages[-1] if messages else None
        findings = final_message.content if final_message else ""

        log_audit_event(
            action=f"task_completed:{task}",
            detail=f"Task '{task}' completed. Output length: {len(findings)} chars",
            confidence="HIGH",
        )

        return CIRAResult(
            findings=findings,
            raw_messages=messages,
            report=findings,
        )

    def query(self, question: str) -> str:
        """
        Run a simple compliance query.

        Args:
            question: A natural-language compliance question.

        Returns:
            The agent's response as a string.
        """
        result = self.run(task="query", input={"question": question})
        return result.findings

    def _build_message(self, task: str, input: dict[str, Any]) -> str:
        """Convert a task + input dict into a user message for the agent."""
        if task == "gap_analysis":
            document = input.get("document", "")
            framework = input.get("framework", "ISO_27001")
            scope = input.get("scope", "general")
            return (
                f"Perform a compliance gap analysis.\n"
                f"Document: {document}\n"
                f"Framework: {framework}\n"
                f"Scope: {scope}\n\n"
                f"Use the gap_analysis_tool to retrieve relevant framework "
                f"requirements, then analyze the document against them. "
                f"If a document path is provided, use parse_document_tool first."
            )

        elif task == "vendor_risk_score":
            vendor = input.get("vendor_name", "")
            contract = input.get("contract_path", "")
            domains = input.get("risk_domains", ["operational", "cyber"])
            return (
                f"Assess third-party vendor risk.\n"
                f"Vendor: {vendor}\n"
                f"Contract: {contract}\n"
                f"Risk Domains: {', '.join(domains)}\n\n"
                f"Use vendor_risk_tool to retrieve relevant compliance "
                f"requirements. If a contract path is provided, use "
                f"parse_document_tool to read it first."
            )

        elif task == "query":
            return input.get("question", str(input))

        else:
            # Generic task — pass the full input as context
            parts = [f"Task: {task}"]
            for key, value in input.items():
                parts.append(f"{key}: {value}")
            return "\n".join(parts)
