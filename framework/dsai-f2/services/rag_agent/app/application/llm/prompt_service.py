class PromptService:

    @staticmethod
    def build_prompt(query: str, context: str) -> str:
        if context.strip():
            return f"""
You are an intelligent assistant.

Use the following context to answer the question.
If the context does not contain the answer, say so clearly.

Context:
{context}

Question:
{query}

STRICT RULES:
- Answer ONLY using the provided context
- If context is empty → say "I don't know"
- Do NOT use external knowledge

Answer:
"""
        else:
            return """
I don't have any relevant information to answer the question.
"""
#         else:
#             return f"""
# You are an intelligent assistant.

# No relevant context was found.
# Answer the question using general knowledge and state that the answer
# is not based on internal documents.

# Question:
# {query}

# Answer:
# """
