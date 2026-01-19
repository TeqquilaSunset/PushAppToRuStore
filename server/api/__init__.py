from fastapi import APIRouter

from .apk import router as apk_router
from .upload import router as upload_router
from .history import router as history_router
from .llm import router as llm_router
from .settings import router as settings_router
from .system import router as system_router
from .package import router as package_router
from .file_upload import router as file_upload_router

# Create main API router
api_router = APIRouter(prefix="/api")

# Include all routers
api_router.include_router(apk_router)
api_router.include_router(upload_router)
api_router.include_router(history_router)
api_router.include_router(llm_router)
api_router.include_router(settings_router)
api_router.include_router(system_router)
api_router.include_router(package_router)
api_router.include_router(file_upload_router)
