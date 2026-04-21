# import os

# # Note: GEMINI_API_KEY is typically loaded via dotenv or environment variables
# # GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") 

# class NERModelConfig:
#     # 💥 FIX: Updated to the working model alias
#     model_name = "gemini-2.0-flash" 
#     extract_entities_path = "/extract_entities"
#     expected_entity_types = [
#         "PERSON", "ORG", "LOC", "DATE",
#         "PRODUCT_ID", "ORDER_ID", "INVOICE", "AMOUNT"
#     ]
#     # entity_mappings is not needed as Gemini uses the Pydantic field names directly


from app.model.models import NERModelConfig
import os

CONFIG_PATH = os.path.join(
    os.path.dirname(__file__),
    "ner_model_config.json"
)

NER_MODEL_CONFIG = NERModelConfig.from_json(CONFIG_PATH)

NER_CLIENT_PORT="0.0.0.0:50054"
