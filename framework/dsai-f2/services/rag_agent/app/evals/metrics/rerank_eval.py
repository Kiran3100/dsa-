class RerankEvaluator:

    def evaluate(self, rerank_events):
        if not rerank_events:
            return {"rerank_enabled": False}

        improvements = 0
        for e in rerank_events:
            original = e["original_order"]
            reranked = e["reranked_order"]

            for i, doc_id in enumerate(reranked):
                if original.index(doc_id) > i:
                    improvements += 1

        return {
            "rerank_enabled": True,
            "improvement_events": improvements,
            "total_events": len(rerank_events)
        }
