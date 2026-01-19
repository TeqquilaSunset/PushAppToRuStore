from pydantic import BaseModel
from typing import Optional


class RuStoreSettings(BaseModel):
    privateKey: str = ""
    hasPrivateKey: bool = False
    keyId: str
    appId: str
    defaultTrack: str = "production"


class LLMSettings(BaseModel):
    provider: str = "openai"
    baseUrl: str
    apiKey: str
    model: str


class AppSettings(BaseModel):
    port: int = 8000
    logLevel: str = "INFO"


class SettingsResponse(BaseModel):
    rustore: RuStoreSettings
    llm: LLMSettings
    app: AppSettings


class UpdateSettingsRequest(BaseModel):
    rustore: Optional[RuStoreSettings] = None
    llm: Optional[LLMSettings] = None
    app: Optional[AppSettings] = None


class UpdateSettingsResponse(BaseModel):
    success: bool
    message: str
    restartRequired: bool = False


class TestConnectionRequest(BaseModel):
    service: str  # rustore, llm
    config: dict


class TestConnectionResponse(BaseModel):
    success: bool
    service: str
    message: str
    details: Optional[dict] = None
