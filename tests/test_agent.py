"""Tests for the CIRA agent core."""

from __future__ import annotations

import pytest
from unittest.mock import patch, MagicMock

from cira.agent import CIRAAgent, CIRAResult


class TestCIRAResult:
    """Tests for the CIRAResult dataclass."""

    def test_empty_result_not_successful(self) -> None:
        result = CIRAResult()
        assert not result.success

    def test_result_with_findings_is_successful(self) -> None:
        result = CIRAResult(findings="Some compliance gaps found.")
        assert result.success

    def test_result_fields(self) -> None:
        result = CIRAResult(
            findings="Gap in A.8.1",
            risk_ratings={"A.8.1": "HIGH"},
            report="Full report here",
        )
        assert result.findings == "Gap in A.8.1"
        assert result.risk_ratings == {"A.8.1": "HIGH"}
        assert result.report == "Full report here"


class TestCIRAAgent:
    """Tests for the CIRAAgent class."""

    @patch("cira.agent.build_graph")
    @patch("cira.agent.setup_logging")
    def test_build_message_gap_analysis(
        self, mock_logging: MagicMock, mock_graph: MagicMock
    ) -> None:
        mock_graph.return_value = MagicMock()
        agent = CIRAAgent()

        message = agent._build_message(
            task="gap_analysis",
            input={
                "document": "policy.pdf",
                "framework": "ISO_27001",
                "scope": "information_security",
            },
        )
        assert "gap analysis" in message.lower()
        assert "ISO_27001" in message
        assert "policy.pdf" in message

    @patch("cira.agent.build_graph")
    @patch("cira.agent.setup_logging")
    def test_build_message_vendor_risk(
        self, mock_logging: MagicMock, mock_graph: MagicMock
    ) -> None:
        mock_graph.return_value = MagicMock()
        agent = CIRAAgent()

        message = agent._build_message(
            task="vendor_risk_score",
            input={
                "vendor_name": "Acme Corp",
                "contract_path": "contract.pdf",
                "risk_domains": ["cyber", "operational"],
            },
        )
        assert "Acme Corp" in message
        assert "vendor" in message.lower()

    @patch("cira.agent.build_graph")
    @patch("cira.agent.setup_logging")
    def test_build_message_query(
        self, mock_logging: MagicMock, mock_graph: MagicMock
    ) -> None:
        mock_graph.return_value = MagicMock()
        agent = CIRAAgent()

        message = agent._build_message(
            task="query",
            input={"question": "What is ISO 27001?"},
        )
        assert "What is ISO 27001?" in message
