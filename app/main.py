from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request

from app.rag import RAGService
from app.schemas import QuestionRequest, AnswerResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize the RAG service when the application starts."""

    app.state.rag_service = RAGService()

    yield

    app.state.rag_service = None


app = FastAPI(
    title="Tavor Trail Gear AI Assistant",
    description="Bilingual English and Hebrew customer-support assistant.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health")
def health_check():
    """Check API availability."""

    return {"status": "ok"}


@app.post("/ask", response_model=AnswerResponse)
def ask_question(
    request: QuestionRequest,
    http_request: Request,
):
    """Answer a customer question using the RAG pipeline."""

    rag_service = http_request.app.state.rag_service

    try:
        result = rag_service.answer_question(request.question)

        return AnswerResponse(**result)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error