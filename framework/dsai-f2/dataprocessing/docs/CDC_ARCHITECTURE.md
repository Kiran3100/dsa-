# CDC Streaming Framework - Complete Architecture

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          DATA SOURCES LAYER                                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐                    │
│  │  MySQL   │  │PostgreSQL│  │ MongoDB  │  │SQL Server│                    │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘                    │
│       │ binlog      │ WAL         │ oplog       │ CDC                        │
└───────┼─────────────┼─────────────┼─────────────┼────────────────────────────┘
        │             │             │             │
        ▼             ▼             ▼             ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        DEBEZIUM CONNECTORS                                   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐                    │
│  │  MySQL   │  │PostgreSQL│  │ MongoDB  │  │SQL Server│                    │
│  │Connector │  │Connector │  │Connector │  │Connector │                    │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘                    │
└───────┼─────────────┼─────────────┼─────────────┼────────────────────────────┘
        │             │             │             │
        │ CDC Events  │ CDC Events  │ CDC Events  │ CDC Events
        ▼             ▼             ▼             ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           KAFKA TOPICS                                       │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │  mysql.db.customers  │  postgres.public.products  │  mongo.crm.data │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
└───────┬─────────────────────────────────────────────────────────────────────┘
        │
        │ Subscribe & Consume
        ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                    dsai CDC STREAMING FRAMEWORK                              │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                      StreamOrchestrator                                │  │
│  │  ┌─────────────────────────────────────────────────────────────────┐  │  │
│  │  │  Source 1: mysql_inventory                                      │  │  │
│  │  │    ├─ KafkaCdcStreamer                                          │  │  │
│  │  │    ├─ CdcEventParser                                            │  │  │
│  │  │    └─ Spark Structured Streaming                               │  │  │
│  │  └─────────────────────────────────────────────────────────────────┘  │  │
│  │  ┌─────────────────────────────────────────────────────────────────┐  │  │
│  │  │  Source 2: postgres_shop                                        │  │  │
│  │  │    ├─ KafkaCdcStreamer                                          │  │  │
│  │  │    ├─ CdcEventParser                                            │  │  │
│  │  │    └─ Spark Structured Streaming                               │  │  │
│  │  └─────────────────────────────────────────────────────────────────┘  │  │
│  │  ┌─────────────────────────────────────────────────────────────────┐  │  │
│  │  │  Source 3: mongo_crm                                            │  │  │
│  │  │    ├─ KafkaCdcStreamer                                          │  │  │
│  │  │    ├─ CdcEventParser                                            │  │  │
│  │  │    └─ Spark Structured Streaming                               │  │  │
│  │  └─────────────────────────────────────────────────────────────────┘  │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                    Framework Integration                              │  │
│  │  • IBaseConnector Interface ✅                                        │  │
│  │  • JobContext Integration ✅                                          │  │
│  │  • Config-Driven Design ✅                                            │  │
│  │  • Fault Tolerance (Checkpointing) ✅                                 │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
└───────┬─────────────────────────────────────────────────────────────────────┘
        │
        │ Write to Sinks
        ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           OUTPUT SINKS                                       │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐      │
│  │  Delta   │  │ Parquet  │  │  Kafka   │  │ Database │  │   API    │      │
│  │   Lake   │  │  Files   │  │  Topics  │  │  Tables  │  │Endpoints │      │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘  └──────────┘      │
└─────────────────────────────────────────────────────────────────────────────┘
```

## 📦 Component Breakdown

### 1. CdcEventParser
```python
┌─────────────────────────────────────┐
│      CdcEventParser                 │
├─────────────────────────────────────┤
│ + parse(raw_event)                  │
│ + parse_batch(events)               │
│ + filter_operations(events, ops)    │
│ + filter_tables(events, tables)     │
├─────────────────────────────────────┤
│ Responsibilities:                   │
│ • Parse Debezium JSON envelopes     │
│ • Normalize across databases        │
│ • Extract before/after states       │
│ • Handle all CDC operations         │
└─────────────────────────────────────┘
```

### 2. KafkaCdcStreamer
```python
┌─────────────────────────────────────┐
│    KafkaCdcStreamer                 │
│    implements IBaseConnector        │
├─────────────────────────────────────┤
│ + get_connection()                  │
│ + validate_source()                 │
│ + read(context, **kwargs)           │
│ + write(data, context, **kwargs)    │
│ + start_stream(context, spark)      │
│ + stop_stream()                     │
│ + connect()                         │
│ + disconnect()                      │
│ + close()                           │
├─────────────────────────────────────┤
│ Responsibilities:                   │
│ • Subscribe to Kafka topics         │
│ • Parse CDC events with Spark       │
│ • Apply filters (ops, tables)       │
│ • Write to configured sinks         │
│ • Manage checkpoints                │
└─────────────────────────────────────┘
```

### 3. StreamOrchestrator
```python
┌─────────────────────────────────────┐
│      StreamOrchestrator             │
├─────────────────────────────────────┤
│ + initialize_spark()                │
│ + register_sources()                │
│ + start_stream(source_name)         │
│ + start_all_streams()               │
│ + stop_stream(source_name)          │
│ + stop_all_streams()                │
│ + get_stream_status(source_name)    │
│ + get_all_stream_status()           │
│ + shutdown()                        │
├─────────────────────────────────────┤
│ Responsibilities:                   │
│ • Manage multiple CDC streams       │
│ • Coordinate stream lifecycle       │
│ • Monitor stream health             │
│ • Graceful shutdown                 │
└─────────────────────────────────────┘
```

## 🔄 Data Flow Sequence

```
1. Database Transaction
   └─> Transaction Log (binlog/WAL/oplog)

2. Debezium Connector
   └─> Monitors log
   └─> Captures change event
   └─> Serializes to JSON
   └─> Publishes to Kafka

3. Kafka Topic
   └─> Stores event (durable, ordered)

4. KafkaCdcStreamer.read()
   └─> Subscribes to topic
   └─> Reads streaming DataFrame
   └─> Parses JSON with Spark
   └─> Extracts CDC fields

5. CdcEventParser (optional)
   └─> Normalizes event structure
   └─> Applies filters

6. Spark Structured Streaming
   └─> Processes events
   └─> Applies transformations
   └─> Maintains checkpoints

7. KafkaCdcStreamer.write()
   └─> Writes to sink
   └─> Updates checkpoint

8. Output Sink
   └─> Stores processed data
```

## 🎯 CDC Operation Handling

```
┌─────────────┬──────────┬─────────┬─────────┬─────────────────┐
│ Operation   │   Code   │ Before  │  After  │  Action         │
├─────────────┼──────────┼─────────┼─────────┼─────────────────┤
│ INSERT      │    c     │  null   │  data   │  Use after      │
│ UPDATE      │    u     │  data   │  data   │  Use after      │
│ DELETE      │    d     │  data   │  null   │  Use before     │
│ READ        │    r     │  null   │  data   │  Use after      │
│ TRUNCATE    │    t     │  null   │  null   │  Special handle │
└─────────────┴──────────┴─────────┴─────────┴─────────────────┘
```

## 📊 Configuration Flow

```
config/multi_source_cdc_config.yml
    │
    ├─> domain_id: "multi_db_cdc"
    │
    ├─> spark:
    │     ├─> executor.memory
    │     └─> log_level
    │
    └─> sources:
          │
          ├─> Source 1 (mysql_inventory)
          │     ├─> kafka: {servers, topics, group_id}
          │     ├─> processing: {filters, checkpoint}
          │     └─> output: {mode, format, path}
          │
          ├─> Source 2 (postgres_shop)
          │     ├─> kafka: {...}
          │     ├─> processing: {...}
          │     └─> output: {...}
          │
          └─> Source 3 (mongo_crm)
                ├─> kafka: {...}
                ├─> processing: {...}
                └─> output: {...}
```

## 🔧 Integration Points

### With dsai Framework

```
┌─────────────────────────────────────┐
│     dsai Framework Core             │
├─────────────────────────────────────┤
│                                     │
│  IBaseConnector ◄───────────────────┼─── KafkaCdcStreamer
│                                     │
│  JobContext ◄───────────────────────┼─── All streaming operations
│                                     │
│  Config System ◄────────────────────┼─── YAML configs
│                                     │
│  Telemetry ◄────────────────────────┼─── Stream metrics (future)
│                                     │
└─────────────────────────────────────┘
```

## ✅ Implementation Status

```
Core Components:
  ✅ CdcEventParser
  ✅ KafkaCdcStreamer
  ✅ StreamOrchestrator

Configuration:
  ✅ Single-source config
  ✅ Multi-source config

Documentation:
  ✅ Integration guide
  ✅ Setup instructions
  ✅ Quick reference
  ✅ Implementation summary

Examples:
  ✅ Single-stream example
  ✅ Multi-stream orchestrator
  ✅ Custom processing

Tests:
  ✅ Parser tests
  ✅ Streamer tests
  ✅ Integration tests

Framework Integration:
  ✅ IBaseConnector compliance
  ✅ JobContext integration
  ✅ Config-driven design
```

---

**🎉 CDC Streaming Framework is production-ready and fully integrated!**
