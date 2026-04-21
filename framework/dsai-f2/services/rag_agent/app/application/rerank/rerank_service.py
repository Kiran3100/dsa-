from app.application.llm.llm_service import LLMService
from app.domain.models.rerank_result import RerankedChunk


class RerankService:
    """
    Reranks retrieved chunks using LLM relevance scoring.
    """

    def __init__(self):
        self.llm_service = LLMService()

    def rerank(self, query: str, retrieved_chunks: list, top_k: int = 5):
        """
        Input: list of RetrievalResult
        Output: list of RerankedChunk
        """

        if not retrieved_chunks:
            return []

        scored_chunks = []

        for chunk in retrieved_chunks:
            text = chunk.payload.get("text", "")
            if not text:
                continue

            prompt = f"""
                Rate the relevance of the following text to the question on a scale of 0 to 10.
                Only return a number.

                Question:
                {query}

                Text:
                {text}
                """

            try:
                score_text = self.llm_service.llm.generate(prompt)
                score = float(score_text.strip())
            except Exception:
                score = 0.0

            scored_chunks.append(
                RerankedChunk(
                    id=chunk.id,
                    score=score,
                    payload=chunk.payload
                )
            )

        # Sort by rerank score (desc)
        scored_chunks.sort(key=lambda x: x.score, reverse=True)

        return scored_chunks[:top_k]
