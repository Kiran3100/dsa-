## In Local
  # To install package
    pip install -r requirements.txt

  # Run the server
    uvicorn app.main:app --reload --port 8000

  # Open Swagger UI
   http://localhost:8000/docs

## To check qdrant has collection and content or not
    curl -X POST http://localhost:6333/collections/tenant_dsai1000_shared_collection/points/scroll \
    -H "Content-Type: application/json" \
    -d '{
        "limit": 10,
        "with_payload": true
    }'

## In Docker 
 docker build -t rag-framework:v1 .

  # verify image 
   docker images | grep rag-framework

  # Run application
   docker run -d   --name rag-framework   -p 8000:8000   --env-file app/.env   rag-framework:v1 

  # (Qdrant + rag-framework) To make down all container & up
   docker compose down
   docker compose up -d

  # Check what all container image running
    docker compose ps

  # Restart only rag-framework
    docker compose restart rag
  
  # Rebuild RAG image + restart only RAG (after code/config changes)
    docker compose up -d --build rag
  
  # Stop only RAG
    docker stop rag-framework

  # Remove only RAG
    docker rm rag-framework

  # Rebuild image 
    docker build -t rag-framework:v1 .

  # Rebuild image
    docker run -d   --name rag-framework   -p 8000:8000   --env-file app/.env   rag-framework:v1

  ### Compose pipeline
  
  ## To build rag-framework code
  docker compose build rag-framework

  ## To run rag-framework 
  docker compose build rag-framework

