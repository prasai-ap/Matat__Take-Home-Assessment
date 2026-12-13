from app.retrieval import Retriever
from app.generation import AnswerGenerator
from app.language import abstention_text


class RAGService:
    """Coordinates retrieval and grounded answer generation."""

    def __init__(self):
        self.retriever = Retriever()
        self.generator = AnswerGenerator()

    def answer_question(self, question: str) -> dict:
        """Return an answer with only its supporting source passages."""

        if not question.strip():
            raise ValueError("Question cannot be empty.")

        # Retrieve six candidate passages.
        passages = self.retriever.retrieve(
            question,
            top_k=6,
        )

        # Remove empty passages so source IDs map consistently.
        passages = [
            passage
            for passage in passages
            if passage.get("content", "").strip()
        ]

        # Generate an answer and identify supporting passage IDs.
        generated_answer = self.generator.generate(
            question,
            passages,
        )

        # Abstentions must not contain sources.
        if not generated_answer.answerable:
            return {
                "answer": generated_answer.answer,
                "answerable": False,
                "sources": [],
            }

        # Keep only valid, unique source IDs.
        valid_source_ids = sorted({
            source_id
            for source_id in generated_answer.source_ids
            if 1 <= source_id <= len(passages)
        })

        # Return no more than five sources.
        selected_passages = [
            passages[source_id - 1]
            for source_id in valid_source_ids[:5]
        ]

        # Fail safely if Gemini provides no valid supporting sources.
        if not selected_passages:
            return {
                "answer": abstention_text(question),
                "answerable": False,
                "sources": [],
            }

        sources = [
            {
                "document": passage["metadata"]["document"],
                "passage": passage["content"],
            }
            for passage in selected_passages
        ]

        return {
            "answer": generated_answer.answer,
            "answerable": True,
            "sources": sources,
        }