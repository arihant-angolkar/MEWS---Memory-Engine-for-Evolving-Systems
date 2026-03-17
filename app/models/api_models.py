from pydantic import BaseModel, Field
from typing import Dict, Any, Optional
from app.models.episode import SourceType

class IngestRequest(BaseModel):
    text: str
    source_type: SourceType
    metadata: Dict[str, Any] = Field(default_factory=dict)
    confidence: float = 1.0
