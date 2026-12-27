from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from google.genai import errors
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.rag import RAGService
from app.schemas import QuestionRequest, AnswerResponse

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"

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

app.mount(
    "/static",
    StaticFiles(directory=STATIC_DIR),
    name="static",
)

@app.get("/health")
def health_check():
    """Check API availability."""

    return {"status": "ok"}

@app.get("/", include_in_schema=False)
def home():
    return FileResponse(STATIC_DIR / "index.html")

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

    except errors.ServerError as error:
        if error.code == 503:

            # Detect whether the question is written in Hebrew.
            is_hebrew = any(
                "\u0590" <= char <= "\u05FF"
                for char in request.question
            )

            if is_hebrew:
                message = (
                    "מצטערים, איננו יכולים ליצור תשובה כרגע. "
                    "אנא נסו שוב מאוחר יותר."
                )
            else:
                message = (
                    "Sorry, I cannot generate a response right now. "
                    "Please try again later."
                )

            return AnswerResponse(
                answer=message,
                answerable=False,
                sources=[],
            )

        raise HTTPException(
            status_code=503,
            detail="The support service is temporarily unavailable. Please try again later.",
        ) from error