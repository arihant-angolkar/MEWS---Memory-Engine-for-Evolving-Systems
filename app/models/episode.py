from datetime import datetime
from enum import Enum
from typing import List, Dict, Optional, Any
from uuid import UUID, uuid4
from pydantic import BaseModel, Field, field_validator
from app.models.collaboration import MemoryScope


class SourceType(str, Enum):
    MEETING = "meeting"
    CHAT = "chat"
    DECISION = "decision"
    TOOL = "tool"

class EpisodeContext(BaseModel):
    """
    Context for an episode containing raw content and metadata.
    Raw text is kept as context/evidence, not the memory itself.
    """
    raw_text: str = Field(..., description="The raw textual content or transcript associated with this episode.")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional context metadata (e.g., location, tool outputs).")

class Episode(BaseModel):
    """
    The atomic unit of memory in MEWS.
    Represents an experience: 'Something happened, at a time, involving entities, with consequences.'
    """
    episode_id: UUID = Field(default_factory=uuid4, description="Unique identifier for the episode.")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="UTC timestamp of the experience.")
    source_type: SourceType = Field(..., description="The type of source this memory comes from.")
    actors: List[str] = Field(default_factory=list, description="List of Entity IDs involved in this episode.")
    context: EpisodeContext = Field(..., description="Contextual data regarding the episode.")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="Confidence score of this memory (0.0 to 1.0).")
    
    # Week 10: Multi-Agent Scopes
    scope: "MemoryScope" = Field(default="GLOBAL", description="Visibility scope of this memory.")
    author_agent_id: Optional[str] = Field(None, description="ID of the agent who created this memory.")

    @field_validator('actors')
    def actors_must_not_be_empty_for_key_events(cls, v, info):
        # Example validation: Decisions usually involve someone.
        # Keeping it loose for now, but this is where invariant logic goes.
        return v
