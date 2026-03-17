from typing import List, Optional
from uuid import UUID, uuid4
from datetime import datetime
from pydantic import BaseModel, Field

class SemanticMemory(BaseModel):
    memory_id: UUID = Field(default_factory=uuid4)
    episode_id: UUID = Field(..., description="Reference to the Episode")
    embedding: List[float] = Field(..., description="Vector embedding of the memory")
    tags: List[str] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    scope: str = Field(default="global", description="global | agent | task")
