from fastapi import APIRouter, HTTPException, Depends
from typing import List, Dict, Any
from app.models.episode import Episode, EpisodeContext, SourceType
from app.models.collaboration import Conflict, MemoryScope
from app.collaboration.arbitrator import ConflictArbitrator
from app.reasoning.engine import ReasoningEngine
from app.reasoning.sampler import SubgraphSampler
from app.reasoning.features import FeatureEncoder
from app.storage.graph_store import Neo4jGraphStore
from app.storage.memory_state_store import MemoryStateStore

router = APIRouter()

def get_arbitrator():
    # Dependency wiring
    graph_store = Neo4jGraphStore()
    encoder = FeatureEncoder()
    sampler = SubgraphSampler(graph_store, encoder)
    reasoning = ReasoningEngine(sampler)
    state_store = MemoryStateStore()
    
    return ConflictArbitrator(reasoning, state_store)

@router.post("/debug/collaboration/check_conflict", response_model=Dict[str, Any])
async def check_conflict(
    episode_data: Dict[str, Any], 
    arbitrator: ConflictArbitrator = Depends(get_arbitrator)
):
    """
    Debug: Checks if a raw episode payload conflicts with known graph state.
    (Mocked for prototype via metadata flag).
    """
    try:
        # Construct ephemeral episode object from dict
        # Just wrapper for the logic test
        ep = Episode(
             source_type=SourceType.CHAT,
             context=EpisodeContext(raw_text=episode_data.get("text", ""), metadata=episode_data.get("metadata", {})),
             scope=episode_data.get("scope", "AGENT_PRIVATE"),
             author_agent_id=episode_data.get("agent_id", "debug_agent")
        )
        
        conflict = arbitrator.detect_conflicts(ep, [])
        if conflict:
            return {"status": "CONFLICT_FOUND", "conflict": conflict.model_dump()}
        return {"status": "NO_CONFLICT"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/debug/collaboration/resolve", response_model=Conflict)
async def resolve_conflict_debug(
    conflict_data: dict, # partial conflict dict or ids
    arbitrator: ConflictArbitrator = Depends(get_arbitrator)
):
    """
    Debug: Forces resolution of a constructed conflict object.
    """
    try:
        # Reconstruct Conflict object
        # If passed raw IDs, we make a dummy conflict
        if "conflicting_memory_ids" in conflict_data:
             c = Conflict(**conflict_data)
        else:
             raise HTTPException(status_code=400, detail="Invalid conflict data")
             
        resolved = arbitrator.resolve_conflict(c)
        return resolved
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/debug/collaboration/promote")
async def try_promote(
    memory_id: str,
    agent_id: str,
    arbitrator: ConflictArbitrator = Depends(get_arbitrator)
):
    """
    Debug: Attempt to promote a memory from PRIVATE to GLOBAL.
    """
    try:
        approved = arbitrator.propose_promotion(memory_id, agent_id)
        return {"memory_id": memory_id, "promotion_approved": approved}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
