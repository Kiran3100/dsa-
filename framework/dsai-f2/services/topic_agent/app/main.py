from fastapi import FastAPI
from app.routes.topic_routes import router as topic_router

app = FastAPI(
    title="Topic Modeling Service",
    description="Analyzes user queries to classify business intent.",
    version="1.0.0"
)
app.include_router(topic_router)

app.get("/", include_in_schema=False)
async def root():
    return {"status": "ok", "service": "Topic Modeling Agent is running."}
