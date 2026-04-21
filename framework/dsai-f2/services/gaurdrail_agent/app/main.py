# app/main.py
from fastapi import FastAPI
from app.routes.guardrails_routes import router as guard_router

app = FastAPI(title="Guardrails Service", version="1.0.0")
app.include_router(guard_router)

@app.get("/", include_in_schema=False)
async def root():
    return {"status": "ok", "service": "Guardrails Service Running"}
