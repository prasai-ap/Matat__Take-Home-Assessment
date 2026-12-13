from pydantic import BaseModel, Field


class QuestionRequest(BaseModel):
    """Incoming customer question."""

    question: str = Field(
        min_length=1,
        description="Customer question in English or Hebrew.",
    )


class Source(BaseModel):
    """A retrieved source passage."""

    document: str
    passage: str


class AnswerResponse(BaseModel):
    """Structured assistant response."""

    answer: str
    answerable: bool
    sources: list[Source] = Field(default_factory=list)