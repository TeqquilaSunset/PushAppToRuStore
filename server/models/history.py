from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class ApkFileInfo(BaseModel):
    name: str
    sizeBytes: int
    path: Optional[str] = None


class VersionInfo(BaseModel):
    name: str
    code: int


class GitInfo(BaseModel):
    commit: Optional[str] = None
    branch: Optional[str] = None
    tag: Optional[str] = None


class HistoryItem(BaseModel):
    id: str
    timestamp: datetime
    apkFile: ApkFileInfo
    version: VersionInfo
    track: str
    changelog: Optional[str] = None
    status: str  # success, error
    rustoreUrl: Optional[str] = None
    notes: Optional[str] = None


class HistoryDetail(HistoryItem):
    apiResponse: Optional[dict] = None
    error: Optional[dict] = None
    gitInfo: Optional[GitInfo] = None


class HistoryListResponse(BaseModel):
    total: int
    items: List[HistoryItem]
