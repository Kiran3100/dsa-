import uuid, json
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request


class CorrelationMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request, call_next):

        body_bytes = await request.body()
        body = {}

        if body_bytes:
            try:
                body = json.loads(body_bytes)
            except:
                pass

        correlation_id = body.get("correlation_id")

        if not correlation_id:
            correlation_id = str(uuid.uuid4())
            body["correlation_id"] = correlation_id

        request.state.correlation_id = correlation_id

        new_body = json.dumps(body).encode()

        async def receive():
            return {"type": "http.request", "body": new_body, "more_body": False}

        request._receive = receive

        response = await call_next(request)
        response.headers["X-Correlation-ID"] = correlation_id
        return response
