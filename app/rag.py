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

        # Stage 1: Retrieve up to 10 candidate passages using FAISS.
        candidates = self.retriever.retrieve(
            question,
            top_k=10,
        )

        # Remove empty passages.
        candidates = [
            passage
            for passage in candidates
            if passage.get("content", "").strip()
        ]

        # Stage 2: Use Gemini to select at most 5 relevant passages.
        selected_passages = self.generator.select_relevant_passages(
            question,
            candidates,
            max_passages=5,
        )

        # Abstain if no relevant evidence is selected.
        if not selected_passages:
            return {
                "answer": abstention_text(question),
                "answerable": False,
                "sources": [],
            }

        # Stage 3: Generate an answer using only selected passages.
        generated_answer = self.generator.generate(
            question,
            selected_passages,
        )

        if not generated_answer.answerable:
            return {
                "answer": generated_answer.answer,
                "answerable": False,
                "sources": [],
            }

        # Keep valid, unique source IDs.
        valid_source_ids = sorted({
            source_id
            for source_id in generated_answer.source_ids
            if 1 <= source_id <= len(selected_passages)
        })

        # Map source IDs back to the selected passages.
        supporting_passages = [
            selected_passages[source_id - 1]
            for source_id in valid_source_ids[:5]
        ]

        # Fail safely if Gemini provides no valid supporting sources.
        if not supporting_passages:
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
            for passage in supporting_passages
        ]

        return {
            "answer": generated_answer.answer,
            "answerable": True,
            "sources": sources,
        }
