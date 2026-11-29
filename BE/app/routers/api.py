from fastapi import APIRouter

from app.routers.health import router as health_router
from app.routers.questions import router as questions_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(questions_router)

# Register feature routers here as they are implemented, e.g. materials,
# topics, quizzes, study plans, and progress.
