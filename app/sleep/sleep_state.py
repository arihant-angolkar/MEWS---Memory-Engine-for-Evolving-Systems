from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

class SleepState(BaseModel):
    """
    Persisted state of the Sleep Engine.
    Used to determine delta scans and incremental training.
    """
    last_sleep_at: datetime = Field(default_factory=datetime.utcnow)
    last_trained_checkpoint: Optional[str] = None
    cycles_completed: int = 0
