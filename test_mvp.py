import pytest
from fastapi.testclient import TestClient
from mvp_app import app

client = TestClient(app)

def test_root_endpoint():
    """Test root endpoint."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Healthcare Cost Navigator MVP"
    assert "endpoints" in data

def test_health_endpoint():
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"

def test_providers_search_no_params():
    """Test providers search with no parameters."""
    response = client.get("/providers")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0

def test_providers_search_with_drg():
    """Test providers search with DRG parameter."""
    response = client.get("/providers?drg=470")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    # Should return hospitals with DRG 470
    for provider in data:
        assert "470" in provider["ms_drg_definition"]

def test_providers_search_with_location():
    """Test providers search with location parameters."""
    response = client.get("/providers?zip=10029&radius_km=40")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    # Should return hospitals in the specified ZIP code
    for provider in data:
        assert provider["provider_zip_code"] == "10029"

def test_providers_search_by_description():
    """Test providers search by procedure description."""
    response = client.get("/providers?drg=knee%20replacement")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    # Should return hospitals with knee replacement procedures
    for provider in data:
        assert "knee" in provider["ms_drg_definition"].lower() or "470" in provider["ms_drg_definition"]

def test_ai_assistant_healthcare_question():
    """Test AI assistant with healthcare question."""
    question = {
        "question": "Who is cheapest for DRG 470 within 25 miles of 10001?"
    }
    response = client.post("/ask", json=question)
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert isinstance(data["answer"], str)
    assert len(data["answer"]) > 0

def test_ai_assistant_non_healthcare_question():
    """Test AI assistant with non-healthcare question."""
    question = {
        "question": "What's the weather today?"
    }
    response = client.post("/ask", json=question)
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert "can only help with hospital" in data["answer"].lower()

def test_ai_assistant_empty_question():
    """Test AI assistant with empty question."""
    question = {
        "question": ""
    }
    response = client.post("/ask", json=question)
    assert response.status_code == 400
    assert "cannot be empty" in response.json()["detail"]

def test_providers_sorted_by_cost():
    """Test that providers are sorted by cost (cheapest first)."""
    response = client.get("/providers?drg=470")
    assert response.status_code == 200
    data = response.json()
    
    if len(data) > 1:
        # Check that costs are in ascending order
        costs = [provider["average_covered_charges"] for provider in data]
        assert costs == sorted(costs)

if __name__ == "__main__":
    pytest.main([__file__])
