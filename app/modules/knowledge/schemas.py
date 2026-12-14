from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    file_name: str
    source_name: str
    chunks: int
    ingested_at: datetime


class SearchRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    k: int = Field(default=5, ge=1, le=10)


class SearchHit(BaseModel):
    source: str | None
    section: str | None
    title: str | None
    text: str
    distance: float
