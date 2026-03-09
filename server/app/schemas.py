from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DocumentBase(BaseModel):
    content: str


class DocumentRead(DocumentBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


# --- Versioning schemas ---

class VersionBase(BaseModel):
    content: str
    label: str | None = None


class VersionCreate(VersionBase):
    pass


class VersionUpdate(BaseModel):
    content: str
    label: str | None = None


class VersionRead(VersionBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    document_id: int
    version_number: int
    created_at: datetime


# --- AI editing schemas ---

class AIEditRequest(BaseModel):
    document_html: str
    instruction: str
    context_file: str | None = None


class AIEditResponse(BaseModel):
    updated_html: str
