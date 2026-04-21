from fastapi import FastAPI
from analytics_service.app.services.analytics_engine import run_full_analytics

app = FastAPI(title="Analytics Engine")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/analytics/run")
def run_analytics():
    result = run_full_analytics()
    return {"status": "completed", "result": result}
