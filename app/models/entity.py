from enum import Enum
from uuid import UUID, uuid4
from pydantic import BaseModel, Field

class EntityType(str, Enum):
    PERSON = "person"
    TOPIC = "topic"
    EVENT = "event"
    CONDITION = "condition"
    TOOL = "tool"
    UNKNOWN = "unknown"

class Entity(BaseModel):
    entity_id: UUID = Field(default_factory=uuid4)
    name: str = Field(..., description="Canonical name of the entity")
    type: EntityType = Field(default=EntityType.UNKNOWN)
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
