from app.application.llm.llm_service import LLMService


class GroundednessEvaluator:

    def __init__(self):
        self.llm = LLMService()

    def evaluate(self, llm_events, retrieval_events):
        scores = []

        retrieval_map = {
            e["correlation_id"]: e for e in retrieval_events
        }

        for e in llm_events:
            rid = e["correlation_id"]
            context = retrieval_map.get(rid, {}).get("context", "")
            answer = e["answer"]

            if not context.strip():
                scores.append(0.0)
                continue

            prompt = f"""
Is the following answer fully supported by the context?
Score from 0 (hallucinated) to 10 (fully grounded).
Only return a number.

Context:
{context}

Answer:
{answer}
"""

            try:
                score = float(self.llm.generate(prompt).strip())
            except Exception:
                score = 0.0

            scores.append(score)

        avg_score = sum(scores) / len(scores) if scores else 0.0

        return {
            "avg_groundedness": avg_score,
            "evaluated_samples": len(scores)
        }
