from fastapi import FastAPI
from app.routes.entity_recognition_routes import router as entity_router

app = FastAPI(
    title="Entity Recognition Service (NER)",
    description="Extracts named entities (Product IDs, Dates, Locations) from text input.",
    version="1.0.0"
)
app.include_router(entity_router)

@app.get("/", include_in_schema=False)
async def root():
    return {"status": "ok", "service": "Entity Recognition Agent is running."}

@app.get("/health", include_in_schema=False)
async def health_check():
    return {"status": "healthy"}
