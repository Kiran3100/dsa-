class RetrievalEvaluator:
    """
    Evaluates retrieval health using proxy metrics.
    """

    def evaluate(self, retrieval_events):
        total = len(retrieval_events)
        zero_hit = sum(1 for e in retrieval_events if len(e["retrieved_chunk_ids"]) == 0)

        return {
            "total_requests": total,
            "zero_hit_rate": zero_hit / total if total else 0.0,
            "non_empty_rate": 1 - (zero_hit / total) if total else 0.0
        }
