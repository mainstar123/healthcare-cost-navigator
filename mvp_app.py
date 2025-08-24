import os
import json
import asyncio
from typing import List, Optional
from datetime import datetime
import random

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import asyncpg
from dotenv import load_dotenv
import openai

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(
    title="Healthcare Cost Navigator MVP",
    description="Basic web service for hospital search and AI assistant",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database connection
async def get_db_connection():
    return await asyncpg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        database=os.getenv("POSTGRES_DB", "healthcare"),
        user=os.getenv("POSTGRES_USER", "admin"),
        password=os.getenv("POSTGRES_PASSWORD", "password")
    )

# Pydantic models
class ProviderResponse(BaseModel):
    provider_id: str
    provider_name: str
    provider_city: str
    provider_state: str
    provider_zip_code: str
    ms_drg_definition: str
    total_discharges: int
    average_covered_charges: float
    average_total_payments: float
    average_medicare_payments: float
    rating: Optional[float] = None
    distance_km: Optional[float] = None

class QuestionRequest(BaseModel):
    question: str

class QuestionResponse(BaseModel):
    answer: str

# Mock data for demonstration (since we don't have the actual CSV)
MOCK_DATA = [
    {
        "provider_id": "330123",
        "provider_name": "MOUNT SINAI HOSPITAL",
        "provider_city": "NEW YORK",
        "provider_state": "NY",
        "provider_zip_code": "10029",
        "ms_drg_definition": "470 – Major Joint Replacement w/o MCC",
        "total_discharges": 1539,
        "average_covered_charges": 84621.0,
        "average_total_payments": 21515.0,
        "average_medicare_payments": 19024.0,
        "rating": 8.5
    },
    {
        "provider_id": "330456",
        "provider_name": "NYU LANGONE HOSPITAL",
        "provider_city": "NEW YORK",
        "provider_state": "NY",
        "provider_zip_code": "10016",
        "ms_drg_definition": "470 – Major Joint Replacement w/o MCC",
        "total_discharges": 1247,
        "average_covered_charges": 89234.0,
        "average_total_payments": 22345.0,
        "average_medicare_payments": 19876.0,
        "rating": 9.0
    },
    {
        "provider_id": "330789",
        "provider_name": "NEW YORK-PRESBYTERIAN HOSPITAL",
        "provider_city": "NEW YORK",
        "provider_state": "NY",
        "provider_zip_code": "10032",
        "ms_drg_definition": "470 – Major Joint Replacement w/o MCC",
        "total_discharges": 987,
        "average_covered_charges": 78945.0,
        "average_total_payments": 19876.0,
        "average_medicare_payments": 17543.0,
        "rating": 7.8
    }
]

@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Healthcare Cost Navigator MVP",
        "version": "1.0.0",
        "endpoints": {
            "providers": "/providers",
            "ai_assistant": "/ask"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}

@app.get("/providers", response_model=List[ProviderResponse])
async def search_providers(
    drg: Optional[str] = Query(None, description="MS-DRG code or description"),
    zip_code: Optional[str] = Query(None, description="ZIP code for location search"),
    radius_km: Optional[int] = Query(50, description="Search radius in kilometers"),
    limit: Optional[int] = Query(20, description="Maximum number of results")
):
    """
    Search for hospitals offering MS-DRG procedures.
    
    - **drg**: MS-DRG code (e.g., "470") or description (e.g., "knee replacement")
    - **zip_code**: ZIP code for location-based search
    - **radius_km**: Search radius in kilometers (default: 50)
    - **limit**: Maximum number of results (default: 20)
    """
    try:
        # For MVP, we'll use mock data and simple filtering
        results = MOCK_DATA.copy()
        
        # Filter by DRG if provided
        if drg:
            if drg.isdigit():
                # Search by DRG code
                results = [r for r in results if "470" in r["ms_drg_definition"]]
            else:
                # Search by description using simple text matching
                results = [r for r in results if drg.lower() in r["ms_drg_definition"].lower()]
        
        # Filter by ZIP code if provided (simplified distance calculation)
        if zip_code:
            # For MVP, we'll just filter by exact ZIP match
            # In production, you'd implement proper distance calculation
            results = [r for r in results if r["provider_zip_code"] == zip_code]
        
        # Sort by average_covered_charges (ascending - cheapest first)
        results.sort(key=lambda x: x["average_covered_charges"])
        
        # Apply limit
        if limit:
            results = results[:limit]
        
        # Convert to response model
        response_data = []
        for result in results:
            response_data.append(ProviderResponse(**result))
        
        return response_data
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error searching providers: {str(e)}")

@app.post("/ask", response_model=QuestionResponse)
async def ask_question(request: QuestionRequest):
    """
    Natural language interface for healthcare queries.
    
    Examples:
    - "Who is cheapest for DRG 470 within 25 miles of 10001?"
    - "Which hospitals have the best ratings for heart surgery?"
    - "What's the average cost for knee replacement in NYC?"
    """
    try:
        question = request.question.strip()
        
        if not question:
            raise HTTPException(status_code=400, detail="Question cannot be empty")
        
        # Check if question is healthcare-related
        healthcare_keywords = [
            "hospital", "cost", "price", "rating", "drg", "procedure", 
            "knee", "heart", "surgery", "replacement", "cheapest", "best"
        ]
        
        is_healthcare_related = any(keyword in question.lower() for keyword in healthcare_keywords)
        
        if not is_healthcare_related:
            return QuestionResponse(
                answer="I can only help with hospital pricing and quality information. Please ask about medical procedures, costs, or hospital ratings."
            )
        
        # For MVP, we'll provide a simple response based on mock data
        # In production, you'd use OpenAI to convert NL to SQL and query the database
        
        if "cheapest" in question.lower() or "lowest cost" in question.lower():
            cheapest = min(MOCK_DATA, key=lambda x: x["average_covered_charges"])
            return QuestionResponse(
                answer=f"Based on the data, {cheapest['provider_name']} has the lowest cost for {cheapest['ms_drg_definition']} at ${cheapest['average_covered_charges']:,.2f}."
            )
        
        elif "best ratings" in question.lower() or "highest rating" in question.lower():
            best_rated = max(MOCK_DATA, key=lambda x: x["rating"])
            return QuestionResponse(
                answer=f"Based on the data, {best_rated['provider_name']} has the highest rating ({best_rated['rating']}/10) for {best_rated['ms_drg_definition']}."
            )
        
        elif "470" in question or "knee replacement" in question.lower():
            knee_procedures = [r for r in MOCK_DATA if "470" in r["ms_drg_definition"]]
            if knee_procedures:
                cheapest_knee = min(knee_procedures, key=lambda x: x["average_covered_charges"])
                return QuestionResponse(
                    answer=f"For knee replacement (DRG 470), {cheapest_knee['provider_name']} offers the lowest cost at ${cheapest_knee['average_covered_charges']:,.2f}."
                )
        
        # Default response
        return QuestionResponse(
            answer="I can help you find information about hospital costs and ratings. Try asking about specific procedures like 'knee replacement' or 'DRG 470', or ask about the cheapest or best-rated hospitals."
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing question: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
