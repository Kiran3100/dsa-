## kubectl create namespace otel-demo
## kubectl config set-context --current --namespace=otel-demo
## kubectl get svc

## To run in local, port setting to MS
    kubectl port-forward svc/otel-collector  8080:8080

## Elasticsearch
    http://localhost:9200/otel-logs*/_search?pretty
    http://localhost:9200/otel-logs/_search

    curl http://localhost:9200/_cat/indices?v


## Jaeger
    http://localhost:16686/search

## Prometheus
    http://localhost:9090/

## Docker
    docker-compose up --build
    docker-compose down

Application Services
        │
        ▼
OpenTelemetry SDK
        │
        ▼
OTEL Collector
   ├── Logs → Elasticsearch
   ├── Traces → Jaeger
   └── Metrics → Prometheus

##🔗 Access Kibana
http://localhost:5601
Open Kibana in browser
Go to Stack Management → Index Patterns
Create index pattern:
otel-logs*
