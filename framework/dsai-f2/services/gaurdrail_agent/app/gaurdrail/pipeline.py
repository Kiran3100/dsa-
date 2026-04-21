# app/guardrails/pipeline.py
from typing import Dict, Any, List
from app.config.config import (
    ENABLED_GUARDRAILS,
    GUARDRAIL_ORDER,
    get_llm_config
)
from app.gaurdrail.factory import GuardrailFactory
from app.llm.factory import LLMFactory

class GuardrailsPipeline:
    """
    Main orchestrator for guardrails and LLM generation
    Follows factory pattern for both guardrails and LLMs
    """
    
    def __init__(self):
        # Initialize guardrails based on config
        self.guardrails = []
        self._init_guardrails()
        
        # Initialize LLM based on config
        self.llm = None
        self._init_llm()
    
    def _init_guardrails(self):
        """Initialize enabled guardrails in specified order"""
        for guardrail_name in GUARDRAIL_ORDER:
            if guardrail_name in ENABLED_GUARDRAILS:
                try:
                    guardrail = GuardrailFactory.create(guardrail_name)
                    self.guardrails.append(guardrail)
                    print(f"✓ Initialized guardrail: {guardrail_name}")
                except Exception as e:
                    print(f"✗ Failed to initialize {guardrail_name}: {e}")
    
    def _init_llm(self):
        """Initialize LLM provider based on config"""
        try:
            llm_config = get_llm_config()
            
            if not llm_config["api_key"]:
                print(f"⚠ No API key for {llm_config['provider']}, LLM generation disabled")
                return
            
            self.llm = LLMFactory.create(
                provider=llm_config["provider"],
                model_name=llm_config["model"],
                api_key=llm_config["api_key"]
            )
            
            print(f"✓ Initialized LLM: {llm_config['provider']} ({llm_config['model']})")
        
        except Exception as e:
            print(f"✗ Failed to initialize LLM: {e}")
    
    async def process(self, text: str) -> Dict[str, Any]:
        """
        Process text through guardrails pipeline and generate response
        
        Args:
            text: User input text
        
        Returns:
            Dict containing:
                - allowed: Boolean
                - response: Generated text (if allowed)
                - reason: Block reason (if blocked)
                - guardrail_results: Results from each guardrail
        """
        guardrail_results = []
        
        # Run through all guardrails
        for guardrail in self.guardrails:
            try:
                result = await guardrail.check(text)
                guardrail_results.append({
                    "guardrail": guardrail.name,
                    "result": result
                })
                
                # If any guardrail blocks, stop processing
                if not result.get("safe", True):
                    return {
                        "allowed": False,
                        "reason": f"Blocked by {guardrail.name}",
                        "message": result.get("message", "Content not allowed"),
                        "issues": result.get("issues", []),
                        "guardrail_results": guardrail_results,
                        "blocked_by": guardrail.name
                    }
            
            except Exception as e:
                # Log error but continue with other guardrails
                guardrail_results.append({
                    "guardrail": guardrail.name,
                    "error": str(e),
                    "result": {"safe": True, "error": str(e)}
                })
        
        # All guardrails passed - generate response
        response_text = "All safety checks passed."
        llm_info = None
        
        if self.llm:
            try:
                llm_response = await self.llm.generate(text)
                response_text = llm_response["text"]
                llm_info = {
                    "provider": llm_response["provider"],
                    "model": llm_response["model"],
                    "usage": llm_response.get("usage")
                }
            except Exception as e:
                response_text = f"LLM generation failed: {str(e)}"
                llm_info = {"error": str(e)}
        
        return {
            "allowed": True,
            "response": response_text,
            "guardrail_results": guardrail_results,
            "llm_info": llm_info
        }
    
    def get_status(self) -> Dict[str, Any]:
        """Get pipeline status and configuration"""
        return {
            "enabled_guardrails": [g.name for g in self.guardrails],
            "llm_provider": self.llm.provider_name if self.llm else None,
            "llm_model": self.llm.model_name if self.llm else None,
            "available_guardrails": GuardrailFactory.get_available_guardrails(),
            "available_llm_providers": LLMFactory.get_available_providers()
        }