from typing import Optional

from fastapi import APIRouter, HTTPException
from loguru import logger
from pydantic import BaseModel

from core.opik_monitoring import track_prompt
from services.ai_service import AIService

router = APIRouter()

class QuestionRequest(BaseModel):
    question: str

class QuestionResponse(BaseModel):
    answer: str
    sources: Optional[list] = None
    confidence: Optional[float] = None

@router.post("/ask", response_model=QuestionResponse)
async def ask_question(request: QuestionRequest):
    """
    Ask a natural language question about healthcare providers and procedures.
    
    Examples:
    - "Who is cheapest for DRG 470 within 25 miles of 10001?"
    - "Which hospitals have the best ratings for heart surgery?"
    - "What's the average cost for knee replacement in NYC?"
    - "Find hospitals offering cardiac procedures near me"
    - "Compare costs between Mount Sinai and NYU Langone"
    """
    try:
        # Validate question
        if not request.question.strip():
            raise HTTPException(status_code=400, detail="Question cannot be empty")
        
        if len(request.question) > 500:
            raise HTTPException(status_code=400, detail="Question too long (max 500 characters)")
        
        # Create AI service and get response
        ai_service = AIService()
        response = await ai_service.process_question(request.question)
        
        # Track the interaction
        track_prompt(
            prompt=request.question,
            response=response["answer"],
            metadata={
                "question_length": len(request.question),
                "has_sources": bool(response.get("sources")),
                "confidence": response.get("confidence")
            },
            tags=["ai_assistant", "nl_query"]
        )
        
        logger.info(f"Processed AI question: {request.question[:50]}...")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing AI question: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/ask/examples")
async def get_example_questions():
    """
    Get example questions that the AI assistant can answer.
    """
    examples = [
        {
            "category": "Cost-related",
            "examples": [
                "What's the cheapest hospital for knee replacement near me?",
                "Who has the lowest cost for DRG 470 within 30 miles of 10001?",
                "What's the average cost for heart surgery in NYC?"
            ]
        },
        {
            "category": "Quality-related", 
            "examples": [
                "Which hospitals have the best ratings for heart surgery?",
                "Find hospitals with high ratings for cardiac procedures",
                "What are the top-rated hospitals for knee replacement?"
            ]
        },
        {
            "category": "Location-based",
            "examples": [
                "Find hospitals offering DRG 470 within 30 miles of 10001",
                "Which hospitals perform knee replacements near 10032?",
                "Show me cardiac surgery providers in Manhattan"
            ]
        },
        {
            "category": "Comparison",
            "examples": [
                "Compare costs between Mount Sinai and NYU Langone for cardiac procedures",
                "Which is better for knee replacement: Hospital A or Hospital B?",
                "Compare ratings and costs for heart surgery providers"
            ]
        },
        {
            "category": "Volume-based",
            "examples": [
                "Which hospitals perform the most knee replacements in NYC?",
                "Find hospitals with high volume for cardiac procedures",
                "Show me the busiest hospitals for DRG 470"
            ]
        }
    ]
    
    return {
        "message": "Example questions for the AI assistant",
        "examples": examples
    }
