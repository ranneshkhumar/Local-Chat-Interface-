from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class MessageRole(str, Enum):
    """Supported roles in the Ollama conversation payload."""
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


class ChatMessage(BaseModel):
    """Represents a single message in the chat history."""
    role: MessageRole
    content: str


class ChatRequest(BaseModel):
    """The request payload expected by Ollama's /api/chat endpoint."""
    model: str
    messages: List[ChatMessage]
    stream: bool = False
    options: Optional[dict] = Field(default=None, description="Model generation options (sampling parameters)")


class ChatResponse(BaseModel):
    """The response payload returned by Ollama's /api/chat endpoint (stream=False)."""
    model: str
    created_at: str
    message: ChatMessage
    done: bool
    
    # Performance metrics (optional, measured in nanoseconds)
    total_duration: Optional[int] = Field(default=None, description="Total request processing time")
    load_duration: Optional[int] = Field(default=None, description="Time spent loading the model")
    prompt_eval_count: Optional[int] = Field(default=None, description="Number of tokens in the prompt")
    prompt_eval_duration: Optional[int] = Field(default=None, description="Time spent evaluating the prompt")
    eval_count: Optional[int] = Field(default=None, description="Number of tokens generated in the response")
    eval_duration: Optional[int] = Field(default=None, description="Time spent generating tokens")
