from app.evals.loaders.telemetry_loader import TelemetryLoader
from app.evals.metrics.retrieval_eval import RetrievalEvaluator
from app.evals.metrics.rerank_eval import RerankEvaluator
from app.evals.metrics.groundedness_eval import GroundednessEvaluator

class EvalPipeline:

    def run(self):
        loader = TelemetryLoader()

        retrieval_events = loader.load("retrieval")
        rerank_events = loader.load("rerank")
        llm_events = loader.load("llm")

        results = {}

        results["retrieval"] = RetrievalEvaluator().evaluate(retrieval_events)
        results["rerank"] = RerankEvaluator().evaluate(rerank_events)
        results["groundedness"] = GroundednessEvaluator().evaluate(
            llm_events, retrieval_events
        )

        return results

    
    
    # def eval_rerank_gain(original, reranked):
    #     improvements = 0
    #     for i, doc_id in enumerate(reranked):
    #         if original.index(doc_id) > i:
    #             improvements += 1
    #     return improvements / len(reranked)