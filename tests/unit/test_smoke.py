"""Smoke tests — verify app starts and basic endpoints respond."""

from fastapi.testclient import TestClient


class TestSmoke:
    """Basic smoke tests for the FastAPI app."""

    def test_root_endpoint_returns_service_identity(self, client: TestClient) -> None:
        """Root endpoint should return service name and version."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["service"] == "cammus-leadgen"
        assert "version" in data
        assert data["docs"] == "/docs"

    def test_health_endpoint_returns_ok(self, client: TestClient) -> None:
        """Basic health endpoint should return status ok."""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

    def test_deep_health_returns_structured_response(self, client: TestClient) -> None:
        """Deep health endpoint should return dependency status structure."""
        response = client.get("/health/deep")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "dependencies" in data
        deps = data["dependencies"]
        # SPEC-007 will implement actual checks
        assert "database" in deps
        assert "redis" in deps
