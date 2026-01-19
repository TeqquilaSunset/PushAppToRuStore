from pydantic import BaseModel
from typing import Optional, Dict, Any


class ErrorResponse(BaseModel):
    code: str
    message: str
    details: Optional[str] = None
    suggestion: Optional[str] = None


class HealthResponse(BaseModel):
    status: str
    version: str
    timestamp: str
    services: Dict[str, str]


class AppInfoResponse(BaseModel):
    name: str
    version: str
    buildDate: str
    license: str
    repository: str


class LogEntry(BaseModel):
    timestamp: str
    level: str
    message: str
    context: Optional[Dict[str, Any]] = None


class LogsResponse(BaseModel):
    logs: list[LogEntry]
