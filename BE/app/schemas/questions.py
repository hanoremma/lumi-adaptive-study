from uuid import UUID

from pydantic import BaseModel, Field


# --- Shape requested from Gemini (kept constraint-free for schema compatibility) ---

class GeminiQuestion(BaseModel):
    question: str
    options: list[str]
    answer_index: int
    explanation: str
    source_page: int
    subtopic_id: str | None = None


class GeminiQuestionSet(BaseModel):
    questions: list[GeminiQuestion]


# --- Same shape, validated against the `questions` table constraints ---

class GeneratedQuestion(BaseModel):
    question: str = Field(min_length=1)
    options: list[str] = Field(min_length=4, max_length=4)
    answer_index: int = Field(ge=0, le=3)
    explanation: str = ""
    source_page: int = Field(ge=1)
    subtopic_id: str | None = None


class GeneratedQuestionSet(BaseModel):
    questions: list[GeneratedQuestion] = Field(min_length=1)


# --- API request / response ---

class GenerateQuestionsRequest(BaseModel):
    count: int = Field(default=5, ge=1, le=20)


class QuestionOut(BaseModel):
    id: UUID
    topic_id: UUID
    subtopic_id: UUID | None
    question: str
    options: list[str]
    answer_index: int
    explanation: str | None
    source_page: int
    ai_model: str | None
