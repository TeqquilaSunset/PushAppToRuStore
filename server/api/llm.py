from fastapi import APIRouter

from services import llm_service
from models.llm import GenerateChangelogRequest, GenerateChangelogResponse
from utils.logger import logger

router = APIRouter(prefix="/llm", tags=["LLM"])


@router.post("/generate-changelog", response_model=GenerateChangelogResponse)
async def generate_changelog(request: GenerateChangelogRequest):
    """
    Generate changelog using LLM based on git diff.

    Analyzes git changes and generates a structured changelog.
    """
    logger.info(f"Generating changelog for {request.versionName}")

    result = await llm_service.generate_changelog(
        apk_path=request.apkPath,
        version_name=request.versionName,
        previous_version=request.previousVersion
    )

    return result
