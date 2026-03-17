from fastapi import APIRouter, HTTPException, Depends
from typing import List, Dict, Any
from app.reasoning.engine import ReasoningEngine
from app.reasoning.sampler import SubgraphSampler
from app.reasoning.features import FeatureEncoder
from app.storage.graph_store import Neo4jGraphStore
from app.storage.memory_state_store import MemoryStateStore

router = APIRouter()

def get_reasoning_engine():
    # Dependency wiring
    graph_store = Neo4jGraphStore()
    encoder = FeatureEncoder()
    sampler = SubgraphSampler(graph_store, encoder)
    return ReasoningEngine(sampler)

@router.post("/debug/reasoning/rank")
async def rank_candidates(
    candidate_ids: List[str],
    engine: ReasoningEngine = Depends(get_reasoning_engine)
):
    """
    Debug endpoint to re-rank a list of candidate memory IDs using the GNN.
    Simulates the 'Advisory' integration into retrieval.
    """
    try:
        ranked = engine.rank_candidates(candidate_ids)
        return {"ranked_candidates": ranked}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/debug/reasoning/explain/{node_id}")
async def explain_importance(
    node_id: str,
    engine: ReasoningEngine = Depends(get_reasoning_engine)
):
    """
    Get the learned importance score and attention trace for a specific node.
    """
    try:
        score, trace = engine.compute_importance(node_id)
        return {
            "node_id": node_id,
            "learned_importance_score": score,
            "attention_trace": trace
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
