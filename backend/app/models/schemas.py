"""Pydantic models for API requests/responses."""

from pydantic import BaseModel


class ChatMessage(BaseModel):
    type: str  # "user_message"
    content: str


class AgentEvent(BaseModel):
    type: str = "agent_event"
    agent: str
    phase: str  # Plan, Act, Reason
    message: str
    elapsed_seconds: float = 0.0


class ChatResponse(BaseModel):
    type: str = "chat_message"
    role: str = "assistant"
    content: str


class GenerationComplete(BaseModel):
    type: str = "generation_complete"
    session_id: str
    files_count: int
    repo_path: str


class ErrorMessage(BaseModel):
    type: str = "error"
    message: str
