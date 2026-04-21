# from google import genai
# from pydantic import BaseModel, Field
# from dotenv import load_dotenv
# import os
# import json
# from app.config.config import NERModelConfig # Import for model name consistency

# # --- Configuration & Client Initialization ---
# load_dotenv()
# api_key = os.getenv("GEMINI_API_KEY")

# if not api_key:
#     # In a production environment, you would log an error and exit
#     # For now, raising a standard error
#     raise ValueError("GEMINI_API_KEY not found in environment variables.")

# # Initialize client globally
# client = genai.Client(api_key=api_key)

# # --- Define the Desired JSON Output Schema using Pydantic ---
# class ExtractedEntities(BaseModel):
#     """
#     Schema for the Named Entity Recognition output. 
#     Keys must match the expected entity types.
#     """
#     PERSON: list[str] = Field(default_factory=list, description="Names of people.")
#     ORG: list[str] = Field(default_factory=list, description="Names of organizations.")
#     LOC: list[str] = Field(default_factory=list, description="Names of locations/places.")
#     DATE: list[str] = Field(default_factory=list, description="Dates or time periods.")
#     PRODUCT_ID: list[str] = Field(default_factory=list, description="Alphanumeric product identifiers.")
#     ORDER_ID: list[str] = Field(default_factory=list, description="Alphanumeric order identifiers.")
#     INVOICE: list[str] = Field(default_factory=list, description="Invoice numbers.")
#     AMOUNT: list[str] = Field(default_factory=list, description="Monetary amounts/currency values.")


# def run_ner_inference(text: str) -> dict:
#     """
#     Extracts named entities from text using the Gemini model with a structured Pydantic 
#     response schema and returns the result as a Python dictionary.
#     """
#     try:
#         system_instruction = (
#             "You are an expert Named Entity Recognition (NER) system. "
#             "Your task is to analyze the provided text and extract entities strictly "
#             "according to the required JSON schema. If an entity type is not found, "
#             "return an empty list for that field."
#         )

#         prompt = f"Extract all named entities from the following text:\n\n---\nText: {text}"

#         response = client.models.generate_content(
#             model=NERModelConfig.model_name,
#             contents=[prompt],
#             config=genai.types.GenerateContentConfig(
#                 system_instruction=system_instruction,
#                 response_mime_type="application/json",
#                 response_schema=ExtractedEntities,
#             ),
#         )

#         # The response.text is the guaranteed-valid JSON string.
#         # We parse it here and return the resulting dictionary.
#         return json.loads(response.text)

#     except Exception as e:
#         print(f"[❌ Gemini Inference] Failed for text: '{text[:50]}...'. Error: {e}")
#         # In a real API, you might want to return an empty dict or handle the failure gracefully
#         # For now, we re-raise to fail the request explicitly.
#         raise e

from app.llm.factory.LLMFactory import LLMFactory

async def run_ner_inference(text: str) -> dict:
    """
    Run NER inference using the configured LLM adapter.
    
    Args:
        text: Input text to extract entities from
        
    Returns:
        dict: Extracted entities
    """
    adapter = LLMFactory.get_llm_client()
    # The predict method only takes text as parameter
    return await adapter.predict(text)


