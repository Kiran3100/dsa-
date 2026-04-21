# app/guardrails/factory.py
from typing import Dict, Any
import logging
from app.gaurdrail.profanity_filter import ProfanityFilterGuardrail
from app.gaurdrail.presidio_guardrail import PresidioGuardrail
from app.gaurdrail.content_moderator import ContentModeratorGuardrail
from app.gaurdrail.openai_moderation import OpenAIModerationGuardrail

logger = logging.getLogger(__name__)


class GuardrailFactory:
    """Factory for creating guardrail instances"""
    
    # Registry of available guardrails
    _guardrails = {
        "presidio": PresidioGuardrail,
        "content_moderator": ContentModeratorGuardrail,
        "openai_moderation": OpenAIModerationGuardrail,
        "profanity_filter": ProfanityFilterGuardrail
    }
    
    @classmethod
    def create(cls, guardrail_name: str):
        """
        Create a guardrail instance
        
        Args:
            guardrail_name: Name of the guardrail (presidio, content_moderator, etc.)
        
        Returns:
            Instance of the guardrail
        
        Raises:
            ValueError: If guardrail is not supported
        """
        guardrail_name = guardrail_name.lower()
        
        logger.info(f"GuardrailFactory: Creating guardrail '{guardrail_name}'")
        
        if guardrail_name not in cls._guardrails:
            available = ", ".join(cls._guardrails.keys())
            error_msg = f"Unsupported guardrail: {guardrail_name}. Available guardrails: {available}"
            logger.error(error_msg)
            raise ValueError(error_msg)
        
        guardrail_class = cls._guardrails[guardrail_name]
        logger.debug(f"Using guardrail class: {guardrail_class.__name__}")
        
        try:
            instance = guardrail_class()
            logger.info(f"✓ Successfully created {guardrail_name} guardrail")
            return instance
        except Exception as e:
            error_msg = f"Failed to initialize {guardrail_name} guardrail: {str(e)}"
            logger.error(error_msg, exc_info=True)
            raise RuntimeError(error_msg)
    
    @classmethod
    def register_guardrail(cls, name: str, guardrail_class: type):
        """
        Register a new guardrail (for extensibility)
        
        Args:
            name: Guardrail name
            guardrail_class: Guardrail class
        """
        logger.info(f"Registering new guardrail: {name} -> {guardrail_class.__name__}")
        cls._guardrails[name.lower()] = guardrail_class
        logger.info(f"✓ Guardrail registered: {name}")
    
    @classmethod
    def get_available_guardrails(cls) -> list:
        """Get list of available guardrails"""
        guardrails = list(cls._guardrails.keys())
        logger.debug(f"Available guardrails: {guardrails}")
        return guardrails
