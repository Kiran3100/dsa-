from fastapi import FastAPI
from app.routes.sentiment_routes import router as sentiment_router

app = FastAPI(
    title="Sentiment Analysis Service",
    description="Analyzes text input to classify emotional tone for prioritization and logging.",
    version="1.0.0"
)
app.include_router(sentiment_router)

@app.get("/", include_in_schema=False)
async def root():
    return {"status": "ok", "service": "Sentiment Analysis Agent is running."}

@app.get("/health",include_in_schema = False)
async def health():
    return {"status":"healthy"}


