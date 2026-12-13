from app.retrieval import Retriever
from app.generation import AnswerGenerator


class RAGService:
    """Coordinates retrieval and answer generation."""

    def __init__(self):
        self.retriever = Retriever()
        self.generator = AnswerGenerator()

    def answer_question(self, question: str) -> dict:
        """Return a grounded answer with its source passages."""

        if not question.strip():
            raise ValueError("Question cannot be empty.")

        # Retrieve the five most relevant passages.
        passages = self.retriever.retrieve(
            question,
            top_k=5,
        )

        # Generate an answer using the retrieved passages.
        generated_answer = self.generator.generate(
            question,
            passages,
        )

        # Return sources only when the answer is supported.
        sources = []

        if generated_answer.answerable:
            for passage in passages[:5]:
                sources.append({
                    "document": passage["metadata"]["document"],
                    "passage": passage["content"],
                })

        return {
            "answer": generated_answer.answer,
            "answerable": generated_answer.answerable,
            "sources": sources,
        }