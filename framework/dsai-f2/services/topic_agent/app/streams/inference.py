from typing import List, Dict, Any
from fastapi import HTTPException
from app.model.models import TopicModelConfig
from app.llm.factory.LLMFactory import LLMFactory

def run_zero_shot_classification(text: str, config: TopicModelConfig, label_type: str):
    labels = getattr(config, label_type, [])
    if not labels:
        raise HTTPException(400, f"Label type '{label_type}' not found.")

    llm = LLMFactory.get_llm_client()
    return llm.classify(text, labels)



