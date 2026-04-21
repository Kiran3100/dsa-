from datetime import datetime


class TelemetryService:

    def __init__(self, store):
        self.store = store

    def log_retrieval(self, data):
        #data.timestamp = datetime.utcnow()
        self.store.save("retrieval", data)

    def log_rerank(self, data):
        #data.timestamp = datetime.utcnow()
        self.store.save("rerank", data)

    def log_llm(self, data):
        #data.timestamp = datetime.utcnow()
        self.store.save("llm", data)
