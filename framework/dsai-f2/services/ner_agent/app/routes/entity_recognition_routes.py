from fastapi import APIRouter
from app.model.models import FlinkEvent, EntityDetail, EntityOutput
from app.streams.inference import run_ner_inference
import json # Kept for potential future use, but not needed for loads here

router = APIRouter(tags=["Named Entity Recognition"])
from app.config.config import NER_MODEL_CONFIG
from app.model.models import NERModelConfig

path = "/extract_entities"


@router.post(path, response_model=EntityOutput)
async def extract_entities_endpoint(entity_input: FlinkEvent):

    print(f"[➡️ NER] Received request for ID: {entity_input.correlation_id}")

    # The run_ner_inference function now returns a Python dictionary (dict)
    # The dictionary keys are entity types (e.g., 'PERSON', 'ORG')
    # The dictionary values are lists of strings (e.g., ['John Doe', 'Jane Smith'])
    raw_ner_data = await run_ner_inference(entity_input.raw_query)

    # 💥 FIX: Removed the redundant json.loads(raw_json) call
    # ner_data = json.loads(raw_json)  <-- THIS WAS THE CAUSE OF THE TypeError
    print("[DEBUG] Raw Gemini:", raw_ner_data)

    extracted_entities = []
    expected = {x.upper() for x in NER_MODEL_CONFIG.expected_entity_types}

    # Iterate over the raw_ner_data dictionary (key=entity_type, value=list of words)
    for entity_type, word_list in raw_ner_data.items():
        etype = entity_type.upper()

        # Check if the extracted type is one of our expected types
        if etype not in expected:
            continue
        
        # Iterate over every word found for that entity type
        for word in word_list:
            if word and isinstance(word, str):
                # We use a score of 1.0 as a placeholder since the structured output
                # does not provide a per-word confidence score.
                extracted_entities.append(EntityDetail(
                    entity_type=etype,
                    word=word.strip(),
                    score=1.0  # Placeholder score
                ))

    print(f"[✅ NER] Extracted {len(extracted_entities)} entities for ID: {entity_input.correlation_id}")
    print (f"[🔍 NER] Entities: {extracted_entities}"   )
    return EntityOutput(
        correlation_id=entity_input.correlation_id,
        extracted_entities=extracted_entities,
        metadata={
            "entity_count": len(extracted_entities)
        }
    )