from fastapi import FastAPI
from app.api.v1.rag_controller import router as rag_router
from app.api.health import router as health_router
from dotenv import load_dotenv
import os
load_dotenv()

def create_app() -> FastAPI:
    app = FastAPI(
        title="RAG Service",
        version="1.0.0",
        author="DSAI Framework Team"
    )
    app.include_router(rag_router, prefix="/rag/v1")
    app.include_router(health_router)
    return app


app = create_app()
