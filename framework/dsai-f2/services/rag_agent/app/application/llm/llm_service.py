from app.factories.llm_factory import LLMFactory
from app.application.llm.prompt_service import PromptService


class LLMService:

    def __init__(self):
        self.llm = LLMFactory.create()
        self.model = self.llm.model
        

    def generate_answer(self, query: str, context: str) -> str:
        prompt = PromptService.build_prompt(query, context)
        return self.llm.generate(prompt)
