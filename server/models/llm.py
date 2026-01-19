from pydantic import BaseModel
from typing import Optional


class GenerateChangelogRequest(BaseModel):
    apkPath: str
    versionName: str
    previousVersion: Optional[str] = None


class GenerateChangelogResponse(BaseModel):
    success: bool
    changelog: Optional[str] = None
    gitDiff: Optional[str] = None
    modelUsed: Optional[str] = None
    tokensUsed: Optional[int] = None
    error: Optional[dict] = None
