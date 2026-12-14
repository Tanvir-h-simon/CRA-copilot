from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class HistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    # Continue a conversation either with client-side history or with a stored conversation_id
    history: list[HistoryMessage] = Field(default_factory=list, max_length=20)
    conversation_id: str | None = Field(default=None, max_length=36)


class ChatResponse(BaseModel):
    conversation_id: str
    answer: str
    tools_used: list[str]


class ChatMessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    role: str
    content: str
    tools_used: list[str]
    created_at: datetime
