import pytest
import asyncio
from httpx import AsyncClient
from fastapi.testclient import TestClient

from inference_pipeline.main import app

# Test client
client = TestClient(app)

class TestAPIEndpoints:
    """Test API endpoints."""
    
    def test_root_endpoint(self):
        """Test root endpoint."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Healthcare Cost Navigator API"
        assert "endpoints" in data
    
    def test_health_endpoint(self):
        """Test health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
    
    def test_providers_search_no_params(self):
        """Test providers search with no parameters."""
        response = client.get("/api/v1/providers")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_providers_search_with_drg(self):
        """Test providers search with DRG parameter."""
        response = client.get("/api/v1/providers?drg=470")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_providers_search_with_location(self):
        """Test providers search with location parameters."""
        response = client.get("/api/v1/providers?zip=10001&radius_km=40")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_providers_search_invalid_radius(self):
        """Test providers search with invalid radius."""
        response = client.get("/api/v1/providers?radius_km=300")
        assert response.status_code == 400
        assert "Radius must be between 1 and 200 km" in response.json()["detail"]
    
    def test_providers_search_invalid_limit(self):
        """Test providers search with invalid limit."""
        response = client.get("/api/v1/providers?limit=150")
        assert response.status_code == 400
        assert "Limit must be between 1 and 100" in response.json()["detail"]
    
    def test_provider_by_id(self):
        """Test getting provider by ID."""
        # First get a list of providers
        response = client.get("/api/v1/providers?limit=1")
        assert response.status_code == 200
        providers = response.json()
        
        if providers:
            provider_id = providers[0]["provider_id"]
            response = client.get(f"/api/v1/providers/{provider_id}")
            assert response.status_code == 200
            data = response.json()
            assert data["provider_id"] == provider_id
    
    def test_provider_by_id_not_found(self):
        """Test getting non-existent provider."""
        response = client.get("/api/v1/providers/nonexistent")
        assert response.status_code == 404
        assert "Provider not found" in response.json()["detail"]
    
    def test_ai_assistant_question(self):
        """Test AI assistant with healthcare question."""
        question = {
            "question": "Who is cheapest for DRG 470 within 25 miles of 10001?"
        }
        response = client.post("/api/v1/ask", json=question)
        assert response.status_code == 200
        data = response.json()
        assert "answer" in data
        assert isinstance(data["answer"], str)
    
    def test_ai_assistant_non_healthcare_question(self):
        """Test AI assistant with non-healthcare question."""
        question = {
            "question": "What's the weather today?"
        }
        response = client.post("/api/v1/ask", json=question)
        assert response.status_code == 200
        data = response.json()
        assert "answer" in data
        assert "healthcare" in data["answer"].lower()
    
    def test_ai_assistant_empty_question(self):
        """Test AI assistant with empty question."""
        question = {"question": ""}
        response = client.post("/api/v1/ask", json=question)
        assert response.status_code == 400
        assert "Question cannot be empty" in response.json()["detail"]
    
    def test_ai_assistant_long_question(self):
        """Test AI assistant with very long question."""
        long_question = "What is the cheapest hospital for knee replacement near me? " * 20
        question = {"question": long_question}
        response = client.post("/api/v1/ask", json=question)
        assert response.status_code == 400
        assert "Question too long" in response.json()["detail"]
    
    def test_ai_assistant_examples(self):
        """Test AI assistant examples endpoint."""
        response = client.get("/api/v1/ask/examples")
        assert response.status_code == 200
        data = response.json()
        assert "examples" in data
        assert isinstance(data["examples"], list)
        assert len(data["examples"]) > 0

class TestDataValidation:
    """Test data validation."""
    
    def test_provider_response_structure(self):
        """Test provider response structure."""
        response = client.get("/api/v1/providers?limit=1")
        assert response.status_code == 200
        providers = response.json()
        
        if providers:
            provider = providers[0]
            required_fields = [
                "provider_id", "provider_name", "provider_city",
                "provider_state", "provider_zip_code"
            ]
            for field in required_fields:
                assert field in provider
                assert provider[field] is not None
    
    def test_procedure_info_structure(self):
        """Test procedure info structure."""
        response = client.get("/api/v1/providers?drg=470&limit=1")
        assert response.status_code == 200
        providers = response.json()
        
        if providers and providers[0].get("procedures"):
            procedure = providers[0]["procedures"][0]
            required_fields = [
                "ms_drg_code", "ms_drg_definition", "total_discharges",
                "average_covered_charges", "average_total_payments",
                "average_medicare_payments"
            ]
            for field in required_fields:
                assert field in procedure

class TestErrorHandling:
    """Test error handling."""
    
    def test_invalid_endpoint(self):
        """Test invalid endpoint."""
        response = client.get("/api/v1/invalid")
        assert response.status_code == 404
    
    def test_invalid_method(self):
        """Test invalid HTTP method."""
        response = client.post("/api/v1/providers")
        assert response.status_code == 405
    
    def test_malformed_json(self):
        """Test malformed JSON in request body."""
        response = client.post(
            "/api/v1/ask",
            data="invalid json",
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 422

if __name__ == "__main__":
    pytest.main([__file__])
