"""Tests for CIRA tools."""

from __future__ import annotations

import json
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from cira.tools.audit_logger import log_audit_event, get_audit_trail


class TestAuditLogger:
    """Tests for the audit trail module."""

    def test_log_and_retrieve_audit_event(self, tmp_path: Path) -> None:
        """Test that audit events are logged and retrievable."""
        with patch("cira.tools.audit_logger.settings") as mock_settings:
            mock_settings.audit_trail_dir = tmp_path

            log_audit_event(
                action="test_action",
                detail="Testing audit trail",
                confidence="HIGH",
            )

            # Check that a file was created
            audit_files = list(tmp_path.glob("audit_*.jsonl"))
            assert len(audit_files) == 1

            # Check file contents
            with open(audit_files[0]) as f:
                event = json.loads(f.readline())

            assert event["action"] == "test_action"
            assert event["detail"] == "Testing audit trail"
            assert event["confidence"] == "HIGH"
            assert "timestamp" in event

    def test_get_empty_audit_trail(self, tmp_path: Path) -> None:
        """Test retrieval when no events exist."""
        with patch("cira.tools.audit_logger.settings") as mock_settings:
            mock_settings.audit_trail_dir = tmp_path
            events = get_audit_trail(date="2099-01-01")
            assert events == []


class TestGapAnalysisTool:
    """Tests for the gap analysis tool."""

    @patch("cira.tools.gap_analysis.similarity_search")
    @patch("cira.tools.gap_analysis.log_audit_event")
    def test_no_results(
        self, mock_audit: MagicMock, mock_search: MagicMock
    ) -> None:
        """Test gap analysis with no matching documents."""
        mock_search.return_value = []

        from cira.tools.gap_analysis import gap_analysis_tool

        result = gap_analysis_tool.invoke({
            "query": "Test query",
            "framework": "ISO_27001",
            "scope": "general",
        })
        assert "No relevant regulatory documents" in result

    @patch("cira.tools.gap_analysis.similarity_search")
    @patch("cira.tools.gap_analysis.log_audit_event")
    def test_with_results(
        self, mock_audit: MagicMock, mock_search: MagicMock
    ) -> None:
        """Test gap analysis with matching documents."""
        from langchain_core.documents import Document

        mock_search.return_value = [
            Document(
                page_content="Requirement: Implement access control",
                metadata={"source_file": "iso27001.pdf", "page": 42},
            ),
        ]

        from cira.tools.gap_analysis import gap_analysis_tool

        result = gap_analysis_tool.invoke({
            "query": "access control policy",
            "framework": "ISO_27001",
            "scope": "information_security",
        })
        assert "Regulatory Knowledge Base Results" in result
        assert "iso27001.pdf" in result
