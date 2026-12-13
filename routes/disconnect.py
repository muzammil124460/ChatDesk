
from fastapi import APIRouter

from contoler.disconnecting.email import router as google_router
from contoler.disconnecting.github import router as github_router
from contoler.disconnecting.notion import router as notion_router

router = APIRouter()

router.include_router(google_router)
router.include_router(github_router)
router.include_router(notion_router)
