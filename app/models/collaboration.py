from enum import Enum
from typing import List, Dict, Optional
from uuid import UUID, uuid4
from datetime import datetime
from pydantic import BaseModel, Field

class MemoryScope(str, Enum):
    GLOBAL = "GLOBAL"             # Shared organizational/world knowledge
    AGENT_PRIVATE = "AGENT_PRIVATE" # Private reasoning and hypotheses
    TASK_EPHEMERAL = "TASK_EPHEMERAL" # Short-lived task-specific memory

class ConflictStatus(str, Enum):
    DETECTED = "DETECTED"
    UNDER_ARBITRATION = "UNDER_ARBITRATION"
    RESOLVED = "RESOLVED"
    UNRESOLVABLE = "UNRESOLVABLE"

class ArbitrationVote(BaseModel):
    agent_id: str
    vote_type: str = "keep" # keep / discard / modify
    weight: float = 1.0 # derived from agent confidence / reputation / reasoning score
    reasoning: str

class Conflict(BaseModel):
    """
    Represents a detected disagreement between memories or agents.
    """
    conflict_id: str = Field(default_factory=lambda: str(uuid4()))
    conflicting_memory_ids: List[str] = Field(..., description="IDs of the memories that contradict each other.")
    detected_at: datetime = Field(default_factory=datetime.utcnow)
    status: ConflictStatus = Field(default=ConflictStatus.DETECTED)
    
    description: str = Field(..., description="Human-readable description of the conflict (e.g. 'Contradictory Semantic Facts').")
    
    votes: List[ArbitrationVote] = Field(default_factory=list)
    resolution_outcome: Optional[str] = None # ID of the winning memory or 'both_kept_with_caveats'
    resolution_explanation: Optional[str] = None
