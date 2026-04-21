# Inbound Data Framework

## Overview

This module provides the **inbound layer** for the framework - the interface that external systems use to push data into your framework for processing.

## Architecture

```
External API / System
        ↓
DataReceiver (Framework Entry Point)
        ↓
Validation → Job Context → Data Envelope
        ↓
Processing Pipeline
```

## Key Components

### 1. **DataReceiver**
The main entry point for receiving data from external systems.

### 2. **InboundRequest**
The contract that external systems must follow when pushing data.

### 3. **InboundValidator**
Validates incoming data against framework requirements.

### 4. **InboundResponse**
Response returned to external systems with status and tracking info.

## Usage

### Basic Example

```python
from core.inbound import DataReceiver, InboundRequest, ReceiverConfig

# Initialize the receiver (typically done once at framework startup)
config = ReceiverConfig(
    strict_validation=True,
    auto_process=True
)
receiver = DataReceiver(config)

# External API pushes data to your framework
request = InboundRequest(
    domain_id="sales",
    source_id="external_crm_api",
    data_type="structured",
    format="json",
    payload={
        "customer_id": 12345,
        "order_amount": 599.99,
        "order_date": "2026-02-05"
    }
)

# Framework receives and processes
response = receiver.receive(request)

# Check response
if response.is_success:
    print(f"Data received! Job ID: {response.job_id}")
    print(f"Trace ID: {response.trace_id}")
else:
    print(f"Error: {response.message}")
    print(f"Errors: {response.validation_errors}")
```

### File Upload Example

```python
from core.inbound import DataReceiver, FileInboundRequest

receiver = DataReceiver()

# External system uploads a file
file_request = FileInboundRequest(
    domain_id="inventory",
    source_id="warehouse_system",
    data_type="structured",
    format="csv",
    payload=file_content,  # File bytes or path
    file_name="inventory_20260205.csv",
    file_size=1024000,
    mime_type="text/csv"
)

response = receiver.receive_file(file_request)
```

### With Callbacks

```python
def on_receive_callback(request, response):
    print(f"Received data from {request.source_id}")
    # Log to monitoring system, send notification, etc.

def on_error_callback(request, error):
    print(f"Error processing {request.source_id}: {error}")
    # Alert, retry logic, etc.

config = ReceiverConfig(
    on_receive=on_receive_callback,
    on_error=on_error_callback
)

receiver = DataReceiver(config)
```

### Async Processing

```python
# Queue for later processing
request = InboundRequest(
    domain_id="analytics",
    source_id="event_stream",
    data_type="structured",
    format="json",
    payload=event_data,
    async_processing=True,  # Process asynchronously
    priority=8  # Higher priority (1-10)
)

response = receiver.receive(request)
# Returns immediately with RECEIVED status
```

## Integration Patterns

### Pattern 1: Direct Integration
External system directly imports and uses the framework:

```python
# In external_api.py
from your_framework.core.inbound import DataReceiver, InboundRequest

receiver = DataReceiver()

def push_to_framework(data):
    request = InboundRequest(
        domain_id="sales",
        source_id="my_api",
        data_type="structured",
        format="json",
        payload=data
    )
    return receiver.receive(request)
```

### Pattern 2: REST Wrapper (Optional)
If external systems need HTTP access, you can create a thin FastAPI wrapper:

```python
# In your_api_wrapper.py (SEPARATE from framework)
from fastapi import FastAPI
from your_framework.core.inbound import DataReceiver, InboundRequest

app = FastAPI()
receiver = DataReceiver()

@app.post("/ingest")
def ingest_data(request: InboundRequest):
    response = receiver.receive(request)
    return response
```

### Pattern 3: Message Queue Integration

```python
# In queue_consumer.py
from your_framework.core.inbound import DataReceiver, InboundRequest
import pika  # or kafka, redis, etc.

receiver = DataReceiver()

def consume_from_queue():
    # Connect to message queue
    connection = pika.BlockingConnection(...)
    channel = connection.channel()
    
    def callback(ch, method, properties, body):
        # Convert message to InboundRequest
        request = InboundRequest(
            domain_id=properties.headers['domain'],
            source_id=properties.headers['source'],
            data_type="structured",
            format="json",
            payload=json.loads(body)
        )
        
        # Push to framework
        response = receiver.receive(request)
        
        if response.is_success:
            ch.basic_ack(delivery_tag=method.delivery_tag)
    
    channel.basic_consume(queue='data_queue', on_message_callback=callback)
    channel.start_consuming()
```

## Data Types Supported

- **structured**: JSON, CSV, Parquet, Avro
- **unstructured**: Text, logs, documents
- **binary**: Files, blobs
- **text**: Plain text, markdown
- **image**: PNG, JPEG, etc.

## Configuration Options

```python
ReceiverConfig(
    strict_validation=True,      # Reject invalid requests
    enable_checksum=False,        # Validate checksums
    auto_process=True,            # Process immediately vs queue
    async_by_default=True,        # Default async mode
    enable_persistence=True,      # Persist received data
    storage_path="/data/inbound", # Where to store
    max_payload_size=100*1024*1024,  # 100MB limit
    on_receive=callback_fn,       # Callback on receive
    on_validate=callback_fn,      # Callback on validation
    on_process=callback_fn,       # Callback on processing
    on_error=callback_fn          # Callback on error
)
```

## Response Status

- **RECEIVED**: Data accepted, queued for processing
- **VALIDATED**: Data validated successfully
- **PROCESSING**: Processing started
- **COMPLETED**: Processing finished
- **FAILED**: Processing failed
- **REJECTED**: Validation failed

## Error Handling

```python
response = receiver.receive(request)

if response.is_error:
    print(f"Status: {response.status}")
    print(f"Message: {response.message}")
    print(f"Errors: {response.validation_errors}")
    print(f"Warnings: {response.validation_warnings}")
```

## Best Practices

1. **Always validate** - Use strict validation in production
2. **Include metadata** - Add context for debugging and tracing
3. **Use batch_id** - Group related data submissions
4. **Set priority** - Critical data gets higher priority
5. **Handle responses** - Check status and errors
6. **Use callbacks** - Monitor and alert on issues
7. **Implement retry logic** - In external systems for failed submissions

## Thread Safety

The `DataReceiver` is thread-safe and can handle concurrent requests from multiple external systems.

## Performance

- Validation: ~1ms per request
- Processing: Depends on pipeline complexity
- Async mode: Returns immediately, processes in background

## Next Steps

After data is received:
1. Validated against schema
2. JobContext created for tracing
3. DataEnvelope wraps payload
4. Routed to appropriate pipeline
5. Processed according to domain rules
6. Results stored/forwarded
