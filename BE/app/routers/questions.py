from uuid import UUID

from fastapi import APIRouter, Depends, status
from supabase import Client

from app.core.supabase import require_supabase
from app.schemas.questions import GenerateQuestionsRequest, QuestionOut
from app.services.questions import generate_questions_for_topic

router = APIRouter(tags=["questions"])


@router.post(
    "/topics/{topic_id}/questions/generate",
    response_model=list[QuestionOut],
    status_code=status.HTTP_201_CREATED,
    summary="Generate soal pilihan ganda untuk satu topik dengan Gemini",
)
def generate_questions(
    topic_id: UUID,
    body: GenerateQuestionsRequest,
    sb: Client = Depends(require_supabase),
) -> list[dict]:
    return generate_questions_for_topic(sb, str(topic_id), body.count)
