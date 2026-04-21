# app/routes.py
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from app.gaurdrail.pipeline import GuardrailsPipeline
router = APIRouter()

# Initialize pipeline once at startup
pipeline = GuardrailsPipeline()

# ===========================
# Request/Response Models
# ===========================
class GuardrailRequest(BaseModel):
    correlation_id: str
    user_id: str
    raw_query: str

class GuardrailResult(BaseModel):
    guardrail: str
    result: Dict[str, Any]

class LLMInfo(BaseModel):
    provider: Optional[str] = None
    model: Optional[str] = None
    usage: Optional[Dict[str, Any]] = None
    error: Optional[str] = None

class GuardrailResponse(BaseModel):
    correlation_id: str
    allowed: bool
    response: Optional[str] = None
    reason: Optional[str] = None
    message: Optional[str] = None
    issues: Optional[List[Any]] = None
    guardrail_results: List[GuardrailResult]
    blocked_by: Optional[str] = None
    llm_info: Optional[LLMInfo] = None

# ===========================
# Endpoints
# ===========================
@router.post("/guardrails", response_model=GuardrailResponse)
async def check_guardrails(req: GuardrailRequest):
    """
    Process input through guardrails and generate response
    
    - Runs through all enabled guardrails in order
    - If any blocks, returns immediately with block reason
    - If all pass, generates LLM response
    """
    try:
        result = await pipeline.process(req.raw_query)
        
        return GuardrailResponse(
            correlation_id=req.correlation_id,
            allowed=result["allowed"],
            response=result.get("response"),
            reason=result.get("reason"),
            message=result.get("message"),
            issues=result.get("issues"),
            guardrail_results=result["guardrail_results"],
            blocked_by=result.get("blocked_by"),
            llm_info=result.get("llm_info")
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing request: {str(e)}"
        )

@router.get("/status")
async def get_status():
    """
    Get current pipeline status and configuration
    
    Returns info about:
    - Enabled guardrails
    - Active LLM provider
    - Available options
    """
    return pipeline.get_status()

@router.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "guardrails-api"
    }