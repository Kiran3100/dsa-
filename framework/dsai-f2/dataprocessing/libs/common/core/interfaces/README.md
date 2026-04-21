End-to-end execution flow (step by step)
🧠 1. Job starts
JobContext created

🔌 2. Load connections
ConnectionFactory.load_config("connections.yml")
connector = ConnectionFactory.create("orders_db")

⚙️ 3. Start compute engine
engine = EngineFactory.create("spark", engine_config)

📥 4. Read data
raw_data = connector.read(context)
context = context.with_data(raw_data)

🔗 5. Build pipeline
builder = PipelineChainBuilder(pipeline_config)
builder.register_stage("validate", ValidateStage)
builder.register_stage("enrich", EnrichStage)

🧱 6. Execute pipeline
context = builder.execute_chain(context)


Each stage:

Reads context

Transforms data

Returns new context

🧠 7. Apply domain logic
context = domain_processor.process(context)

📤 8. Write output
connector.write(context.data, context)

🛑 9. Shutdown
engine.stop()
connector.close()