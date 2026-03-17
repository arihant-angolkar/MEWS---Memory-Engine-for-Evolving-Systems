from enum import Enum
from typing import List, Optional, Any, Dict
from uuid import UUID, uuid4
from datetime import datetime
from pydantic import BaseModel, Field

# --- Enums ---

class NodeType(str, Enum):
    ENTITY = "Entity"
    EVENT = "Event"
    DECISION = "Decision"
    OUTCOME = "Outcome"
    AGENT = "Agent"

class EdgeType(str, Enum):
    INVOLVED_IN = "INVOLVED_IN"       # Entity -> Event
    DISCUSSED = "DISCUSSED"           # Event -> Entity
    MADE_DECISION = "MADE_DECISION"   # Event -> Decision
    CAUSED = "CAUSED"                 # Decision -> Outcome
    LED_TO = "LED_TO"                 # Event -> Outcome
    USED_BY = "USED_BY"               # Decision -> Agent
    AFFECTED = "AFFECTED"             # Outcome -> Entity
    FOLLOWED_BY = "FOLLOWED_BY"       # Event -> Event

# --- Base Models ---

class GraphElement(BaseModel):
    """Base class for Nodes and Edges."""
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    source_episode_ids: List[UUID] = Field(..., description="Provenance: List of Episodes providing this fact")
    properties: Dict[str, Any] = Field(default_factory=dict)

# --- Nodes ---

class GraphNode(GraphElement):
    id: str = Field(..., description="Unique ID of the node")
    label: NodeType

class EntityNode(GraphNode):
    label: NodeType = NodeType.ENTITY
    name: str

class EventNode(GraphNode):
    label: NodeType = NodeType.EVENT
    event_type: str = "interaction"

class DecisionNode(GraphNode):
    label: NodeType = NodeType.DECISION
    description: str

class OutcomeNode(GraphNode):
    label: NodeType = NodeType.OUTCOME
    result: str

class AgentNode(GraphNode):
    label: NodeType = NodeType.AGENT
    agent_id: str

# --- Edges ---

class GraphEdge(GraphElement):
    source_id: str
    target_id: str
    relation: EdgeType
