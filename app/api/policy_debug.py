from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Optional
from datetime import datetime

from app.models.memory_state import MemoryState
from app.storage.memory_state_store import MemoryStateStore
from app.memory.policy_engine import MemoryPolicyEngine

router = APIRouter()

def get_state_store():
    return MemoryStateStore()

def get_policy_engine():
    return MemoryPolicyEngine(get_state_store())

@router.get("/debug/memory/importance/{target_id}", response_model=MemoryState)
async def get_importance(
    target_id: str,
    store: MemoryStateStore = Depends(get_state_store)
):
    """
    Get the current importance and lifecycle state of a memory.
    """
    state = store.get_latest_state(target_id)
    if not state:
        # Return default creates state if not found, or 404? 
        # For debug, returning the default state (CREATED) is useful info that it's "fresh".
        return MemoryState(target_id=target_id)
    return state

@router.get("/debug/memory/history/{target_id}", response_model=List[MemoryState])
async def get_history(
    target_id: str,
    store: MemoryStateStore = Depends(get_state_store)
):
    """
    Get the full history of state changes for a memory.
    Useful for visualizing decay/learning over time.
    """
    return store.get_history(target_id)

@router.post("/debug/memory/timetravel/decay")
async def trigger_decay(
    target_ids: List[str],
    engine: MemoryPolicyEngine = Depends(get_policy_engine)
):
    """
    Manually trigger decay calculation for specific memories.
    Simulates the passage of time.
    """
    updated_states = []
    for tid in target_ids:
        engine.apply_decay(tid)
        updated_states.append(tid)
    return {"status": "decay_applied", "targets": updated_states}

@router.post("/debug/memory/suppress")
async def suppress_memory(
    target_id: str,
    reason: str = "manual_debug",
    engine: MemoryPolicyEngine = Depends(get_policy_engine)
):
    """
    Manually suppress a memory.
    """
    engine.suppress_memory(target_id, reason=reason)
    return {"status": "suppressed", "target_id": target_id}
