from google import genai
import json
from app.llm.factory.LLMAdapter import LLMAdapter


class GeminiAdapter(LLMAdapter):
    def __init__(self, config):
        super().__init__(config)

        # Valid model names for google.genai SDK
        self.model_name = config.get("model_name", "gemini-2.5-flash")
        self.api_key = config.get("api_key")

        if not self.api_key:
            raise ValueError("Gemini API key missing in configuration")

        # Initialize the Google GenAI client
        self.client = genai.Client(api_key=self.api_key)

    async def predict(self, text: str) -> dict:
        """
        Extract named entities from text using Gemini (NER).
        """
        system_instruction = (
            "You are an expert Named Entity Recognition (NER) system. "
            "Extract entities and return ONLY valid JSON with no markdown formatting. "
            "If an entity type is missing, return an empty list for that key."
        )

        prompt = f"""Extract named entities from this text and return a JSON object.

Text: {text}

Return JSON with these exact keys:
- PERSON: list of person names
- ORG: list of organizations
- LOC: list of locations
- DATE: list of dates
- PRODUCT_ID: list of product IDs (alphanumeric codes)
- ORDER_ID: list of order IDs (alphanumeric codes)
- INVOICE: list of invoice numbers
- AMOUNT: list of monetary amounts

Example format:
{{
  "PERSON": ["John Doe"],
  "ORG": ["Acme Corp"],
  "LOC": ["New York"],
  "DATE": ["2024-01-15"],
  "PRODUCT_ID": ["PROD-123"],
  "ORDER_ID": ["ORD-456"],
  "INVOICE": ["INV-789"],
  "AMOUNT": ["$500"]
}}
"""

        try:
            # List available models if there's an issue
            try:
                response = self.client.models.generate_content(
                    model=self.model_name,
                    contents=prompt,
                    config=genai.types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        temperature=0,
                        max_output_tokens=500,
                        response_mime_type="application/json"
                    )
                )
            except Exception as model_error:
                # If model not found, try listing available models
                print(f"[⚠️ Model Error]: {model_error}")
                print("[🔍 Attempting to list available models...]")
                
                try:
                    models = self.client.models.list()
                    print("[📋 Available models:]")
                    for model in models:
                        print(f"  - {model.name}")
                except:
                    pass
                
                raise model_error

            raw_text = response.text.strip()
            
            # Remove markdown code blocks if present
            if raw_text.startswith("```"):
                raw_text = raw_text.split("```")[1]
                if raw_text.startswith("json"):
                    raw_text = raw_text[4:]
                raw_text = raw_text.strip()

            try:
                result = json.loads(raw_text)
            except json.JSONDecodeError as je:
                print(f"[❌ Gemini JSON Parse Error]: {je}")
                print(f"[📄 Raw Response]: {raw_text}")
                result = {}

            # Ensure all required fields exist with empty lists as defaults
            expected_fields = [
                "PERSON", "ORG", "LOC", "DATE",
                "PRODUCT_ID", "ORDER_ID", "INVOICE", "AMOUNT"
            ]

            for field in expected_fields:
                if field not in result:
                    result[field] = []
                # Ensure the value is a list
                elif not isinstance(result[field], list):
                    result[field] = [result[field]] if result[field] else []

            return result

        except Exception as e:
            print(f"[❌ Gemini NER Error]: {e}")
            # Return empty structure on error instead of raising
            return {
                "PERSON": [], "ORG": [], "LOC": [], "DATE": [],
                "PRODUCT_ID": [], "ORDER_ID": [], "INVOICE": [], "AMOUNT": []
            }