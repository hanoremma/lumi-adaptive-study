from fastapi import APIRouter

from app.routers.health import router as health_router

api_router = APIRouter()
api_router.include_router(health_router)

# Register feature routers here as they are implemented, e.g. materials,
# topics, quizzes, study plans, and progress.
