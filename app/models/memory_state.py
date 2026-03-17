from enum import Enum
from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field

class MemoryLifecycle(str, Enum):
    CREATED = "CREATED"
    REINFORCED = "REINFORCED"
    DECAYED = "DECAYED"
    PROMOTED = "PROMOTED"
    SUPPRESSED = "SUPPRESSED"

class MemoryState(BaseModel):
    """
    Represents the mutable state of a memory (Episode or GraphNode).
    Stored separately from the immutable memory record.
    """
    target_id: str = Field(..., description="ID of the Episode or GraphNode this state applies to.")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Time of this state snapshot.")
    
    importance: float = Field(default=0.5, ge=0.0, le=1.0, description="Current importance score (0.0 to 1.0).")
    lifecycle: MemoryLifecycle = Field(default=MemoryLifecycle.CREATED, description="Current lifecycle stage.")
    
    last_accessed: Optional[datetime] = Field(None, description="Last time this memory was retrieved or used.")
    access_count: int = Field(default=0, description="Number of times this memory has been accessed.")
    
    effective_usage: float = Field(default=1.0, description="Decay-weighted usage counter (Heat). Higher = Slower Decay.")
    last_outcome: str = Field(default="NONE", description="Last interaction outcome: SUCCESS, FAILURE, CORRECTION.")
    last_correction_timestamp: Optional[datetime] = Field(None, description="Timestamp of last manual correction.")
    
    # Week 8 Sleep Logic
    promotion_evaluated_at: Optional[datetime] = Field(None, description="When promotion was last checked (Idempotency).")
    last_updated_at: datetime = Field(default_factory=datetime.utcnow, description="Time of last state modification (Delta Scan).")

