"""Tests for the CIRA REST API."""

from __future__ import annotations

import pytest
from unittest.mock import patch, MagicMock

from fastapi.testclient import TestClient

from main import app
from cira.config import settings


@pytest.fixture
def client() -> TestClient:
    """Create a test client for the FastAPI app."""
    return TestClient(app)


@pytest.fixture
def auth_headers() -> dict[str, str]:
    """Valid authentication headers."""
    return {"X-API-Key": settings.api_key}


class TestHealthEndpoint:
    """Tests for the /health endpoint."""

    def test_health_check(self, client: TestClient) -> None:
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "llm_provider" in data

    def test_health_no_auth_required(self, client: TestClient) -> None:
        response = client.get("/health")
        assert response.status_code == 200


class TestAnalyzeEndpoint:
    """Tests for the /api/v1/analyze endpoint."""

    def test_missing_api_key(self, client: TestClient) -> None:
        response = client.post("/api/v1/analyze", json={"task": "query"})
        assert response.status_code == 401

    def test_invalid_api_key(self, client: TestClient) -> None:
        response = client.post(
            "/api/v1/analyze",
            json={"task": "query"},
            headers={"X-API-Key": "wrong-key"},
        )
        assert response.status_code == 401


class TestAuditTrailEndpoint:
    """Tests for the /api/v1/audit-trail endpoint."""

    def test_missing_api_key(self, client: TestClient) -> None:
        response = client.get("/api/v1/audit-trail")
        assert response.status_code == 401

    def test_valid_request(
        self, client: TestClient, auth_headers: dict[str, str]
    ) -> None:
        response = client.get("/api/v1/audit-trail", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "events" in data
        assert "total" in data


class TestRegulationsEndpoint:
    """Tests for the /api/v1/regulations/latest endpoint."""

    def test_missing_api_key(self, client: TestClient) -> None:
        response = client.get("/api/v1/regulations/latest")
        assert response.status_code == 401

    def test_valid_request(
        self, client: TestClient, auth_headers: dict[str, str]
    ) -> None:
        response = client.get("/api/v1/regulations/latest", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "announcements" in data
        assert "total" in data
