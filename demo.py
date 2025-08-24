#!/usr/bin/env python3
"""
Healthcare Cost Navigator Demo Script

This script demonstrates the key features of the Healthcare Cost Navigator API.
It shows both the REST API endpoints and the AI assistant capabilities.
"""

import requests
import json
import time
from typing import Dict, Any

class HealthcareCostNavigatorDemo:
    """Demo class for Healthcare Cost Navigator."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.session = requests.Session()
    
    def print_header(self, title: str):
        """Print a formatted header."""
        print("\n" + "="*60)
        print(f" {title}")
        print("="*60)
    
    def print_response(self, response: requests.Response, title: str = "Response"):
        """Print formatted response."""
        print(f"\n{title}:")
        print("-" * 40)
        print(f"Status Code: {response.status_code}")
        print(f"Headers: {dict(response.headers)}")
        
        try:
            data = response.json()
            print(f"Data: {json.dumps(data, indent=2)}")
        except:
            print(f"Text: {response.text}")
    
    def test_health_check(self):
        """Test health check endpoint."""
        self.print_header("1. Health Check")
        
        response = self.session.get(f"{self.base_url}/health")
        self.print_response(response, "Health Check")
        
        if response.status_code == 200:
            print("✅ Health check passed!")
        else:
            print("❌ Health check failed!")
    
    def test_root_endpoint(self):
        """Test root endpoint."""
        self.print_header("2. Root Endpoint")
        
        response = self.session.get(f"{self.base_url}/")
        self.print_response(response, "Root Endpoint")
        
        if response.status_code == 200:
            print("✅ Root endpoint working!")
        else:
            print("❌ Root endpoint failed!")
    
    def test_providers_search(self):
        """Test providers search endpoint."""
        self.print_header("3. Providers Search")
        
        # Test 1: Search by DRG code
        print("\n3.1 Search by DRG Code (470 - Major Joint Replacement)")
        response = self.session.get(f"{self.base_url}/api/v1/providers?drg=470&limit=5")
        self.print_response(response, "DRG 470 Search")
        
        # Test 2: Search by location
        print("\n3.2 Search by Location (ZIP 10001, 40km radius)")
        response = self.session.get(f"{self.base_url}/api/v1/providers?zip=10001&radius_km=40&limit=5")
        self.print_response(response, "Location Search")
        
        # Test 3: Combined search
        print("\n3.3 Combined Search (DRG 470 + Location)")
        response = self.session.get(f"{self.base_url}/api/v1/providers?drg=470&zip=10001&radius_km=40&limit=5")
        self.print_response(response, "Combined Search")
        
        # Test 4: Search by procedure description
        print("\n3.4 Search by Procedure Description (knee replacement)")
        response = self.session.get(f"{self.base_url}/api/v1/providers?drg=knee%20replacement&limit=5")
        self.print_response(response, "Procedure Description Search")
    
    def test_provider_details(self):
        """Test provider details endpoint."""
        self.print_header("4. Provider Details")
        
        # First get a list of providers
        response = self.session.get(f"{self.base_url}/api/v1/providers?limit=1")
        if response.status_code == 200:
            providers = response.json()
            if providers:
                provider_id = providers[0]["provider_id"]
                print(f"\nGetting details for provider: {provider_id}")
                
                response = self.session.get(f"{self.base_url}/api/v1/providers/{provider_id}")
                self.print_response(response, f"Provider {provider_id} Details")
                
                if response.status_code == 200:
                    print("✅ Provider details retrieved successfully!")
                else:
                    print("❌ Failed to get provider details!")
            else:
                print("❌ No providers found to test details endpoint!")
        else:
            print("❌ Failed to get providers list!")
    
    def test_ai_assistant(self):
        """Test AI assistant endpoint."""
        self.print_header("5. AI Assistant")
        
        # Test questions
        test_questions = [
            {
                "question": "Who is cheapest for DRG 470 within 25 miles of 10001?",
                "description": "Cost-based search with location"
            },
            {
                "question": "Which hospitals have the best ratings for heart surgery?",
                "description": "Quality-based search"
            },
            {
                "question": "What's the average cost for knee replacement in NYC?",
                "description": "Average cost analysis"
            },
            {
                "question": "Find hospitals offering cardiac procedures near 10032",
                "description": "Procedure and location search"
            },
            {
                "question": "What's the weather today?",
                "description": "Non-healthcare question (should be rejected)"
            }
        ]
        
        for i, test_case in enumerate(test_questions, 1):
            print(f"\n5.{i} {test_case['description']}")
            print(f"Question: {test_case['question']}")
            
            response = self.session.post(
                f"{self.base_url}/api/v1/ask",
                json={"question": test_case["question"]},
                headers={"Content-Type": "application/json"}
            )
            
            self.print_response(response, f"AI Response {i}")
            
            if response.status_code == 200:
                print("✅ AI assistant responded successfully!")
            else:
                print("❌ AI assistant failed!")
            
            time.sleep(1)  # Rate limiting
    
    def test_ai_examples(self):
        """Test AI assistant examples endpoint."""
        self.print_header("6. AI Assistant Examples")
        
        response = self.session.get(f"{self.base_url}/api/v1/ask/examples")
        self.print_response(response, "AI Examples")
        
        if response.status_code == 200:
            print("✅ AI examples retrieved successfully!")
        else:
            print("❌ Failed to get AI examples!")
    
    def test_error_handling(self):
        """Test error handling."""
        self.print_header("7. Error Handling")
        
        # Test 1: Invalid radius
        print("\n7.1 Invalid Radius (300km)")
        response = self.session.get(f"{self.base_url}/api/v1/providers?radius_km=300")
        self.print_response(response, "Invalid Radius Error")
        
        # Test 2: Invalid limit
        print("\n7.2 Invalid Limit (150)")
        response = self.session.get(f"{self.base_url}/api/v1/providers?limit=150")
        self.print_response(response, "Invalid Limit Error")
        
        # Test 3: Non-existent provider
        print("\n7.3 Non-existent Provider")
        response = self.session.get(f"{self.base_url}/api/v1/providers/nonexistent")
        self.print_response(response, "Non-existent Provider Error")
        
        # Test 4: Empty question
        print("\n7.4 Empty Question")
        response = self.session.post(
            f"{self.base_url}/api/v1/ask",
            json={"question": ""},
            headers={"Content-Type": "application/json"}
        )
        self.print_response(response, "Empty Question Error")
    
    def run_full_demo(self):
        """Run the complete demo."""
        print("🏥 Healthcare Cost Navigator Demo")
        print("=" * 60)
        print("This demo will test all major features of the API.")
        print("Make sure the API is running on http://localhost:8000")
        print("=" * 60)
        
        try:
            # Run all tests
            self.test_health_check()
            self.test_root_endpoint()
            self.test_providers_search()
            self.test_provider_details()
            self.test_ai_assistant()
            self.test_ai_examples()
            self.test_error_handling()
            
            print("\n" + "="*60)
            print(" 🎉 Demo Completed Successfully!")
            print("="*60)
            print("\nKey Features Demonstrated:")
            print("✅ Health monitoring")
            print("✅ Provider search by DRG code and location")
            print("✅ Provider details with procedures")
            print("✅ AI assistant with natural language queries")
            print("✅ Error handling and validation")
            print("✅ Example questions and documentation")
            
        except requests.exceptions.ConnectionError:
            print("\n❌ Connection Error!")
            print("Make sure the API is running on http://localhost:8000")
            print("Run: docker-compose up -d")
        except Exception as e:
            print(f"\n❌ Demo failed with error: {e}")

def main():
    """Main function."""
    demo = HealthcareCostNavigatorDemo()
    demo.run_full_demo()

if __name__ == "__main__":
    main()
