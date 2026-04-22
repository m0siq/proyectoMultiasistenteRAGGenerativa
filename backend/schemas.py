"""
schemas.py - Pydantic models for API request/response validation.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# --- Assistant Schemas ---

class AssistantCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, description="Name of the assistant")
    system_prompt: Optional[str] = Field(
        default="",
        description="Custom system prompt for the assistant"
    )
    description: Optional[str] = Field(
        default="",
        description="Description of what this assistant does"
    )


class AssistantResponse(BaseModel):
    id: str
    name: str
    system_prompt: str
    description: str
    created_at: datetime

    class Config:
        from_attributes = True


# --- Chat Schemas ---

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="User message to send to the assistant")


class ChatMessageResponse(BaseModel):
    id: str
    assistant_id: str
    role: str
    content: str
    sources: str
    timestamp: datetime

    class Config:
        from_attributes = True


class ChatResponse(BaseModel):
    answer: str
    sources: list[str]
    message_id: str


# --- Upload Response ---

class UploadResponse(BaseModel):
    message: str
    files_processed: list[str]
    total_chunks: int
