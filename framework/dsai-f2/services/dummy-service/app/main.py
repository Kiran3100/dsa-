from fastapi import FastAPI, Request

app = FastAPI()

# Keys that should NOT be forwarded to agents
BLOCKED_KEYS = {"user_id", "roles"}

def sanitize_payload(data: dict):
    """Remove unwanted keys and inject agent_metadata."""
    cleaned = {k: v for k, v in data.items() if k not in BLOCKED_KEYS}

    # Move metadata into agent_metadata
    if "metadata" in cleaned:
        cleaned["agent_metadata"] = cleaned.pop("metadata")

    return cleaned


@app.post("/rag")
async def rag_endpoint(request: Request):
    data = sanitize_payload(await request.json())
    return {
        "status": "success",
        "result": {
            "text": f"RAG called successfully for query: {data.get('raw_query')}",
            "payload": data
        }
    }


@app.post("/api")
async def api_endpoint(request: Request):
    data = sanitize_payload(await request.json())
    return {
        "status": "success",
        "result": {
            "text": f"API integration called for query: {data.get('raw_query')}",
            "payload": data
        }
    }


@app.post("/custom")
async def custom_endpoint(request: Request):
    data = sanitize_payload(await request.json())
    return {
        "status": "success",
        "result": {
            "text": f"Custom model executed for query: {data.get('raw_query')}",
            "payload": data
        }
    }
