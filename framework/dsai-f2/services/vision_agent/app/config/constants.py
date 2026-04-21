import os

# gRPC Server config
GRPC_HOST = os.getenv("GRPC_HOST", "0.0.0.0")
GRPC_PORT = int(os.getenv("GRPC_PORT", 50057))

# Supported file types
SUPPORTED_IMAGE_TYPES = (".png", ".jpg", ".jpeg")
SUPPORTED_DOC_TYPES   = (".pdf", ".docx")
SUPPORTED_TYPES       = SUPPORTED_IMAGE_TYPES + SUPPORTED_DOC_TYPES