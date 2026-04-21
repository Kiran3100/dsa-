from fastapi import FastAPI
from app.routes.anamoly_detector_routes import router

app = FastAPI(
    title="Anomaly Detection Service",
    description="Analyzes structured input data for unusual patterns or deviation from norms.",
    version="1.0.0"
)

app.include_router(router)

@app.get("/", include_in_schema=False)
async def root():
    return {
        "status": "ok",
        "service": "Anomaly Detection Agent is running."
    }