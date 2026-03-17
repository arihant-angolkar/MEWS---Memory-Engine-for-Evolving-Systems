import logging
from typing import List, Optional
from pydantic import BaseModel, Field
from app.models.memory_state import MemoryLifecycle
from app.models.episode import Episode

logger = logging.getLogger("mews.belief")

class Belief(BaseModel):
    content: str
    episode_id: str
    confidence: str = Field(..., description="HIGH or MEDIUM")
    importance: float
    source_lifecycle: MemoryLifecycle

class BeliefResolver:
    """
    Deterministic layer to resolve a single belief from conflicting memory candidates.
    Philosophy: "Memory can be messy. Belief must not be."
    """
    
    def __init__(self, confidence_threshold: float = 0.2):
        self.confidence_threshold = confidence_threshold

    def resolve(self, candidates: List[tuple]) -> Optional[Belief]:
        """
        Input: List of (Episode, MemoryState, vector_score) tuples.
        Output: Single resolved Belief or None.
        """
        if not candidates:
            logger.info("  [BELIEF] No candidates to resolve.")
            return None

        # 1. Filter
        valid_candidates = []
        rejected_count = 0
        
        for ep, state, score in candidates:
            # Rule 1: No SUPPRESSED
            if state.lifecycle == MemoryLifecycle.SUPPRESSED:
                rejected_count += 1
                continue
            
            # Rule 2: No DECAYED (Strict Ignorance)
            if state.lifecycle == MemoryLifecycle.DECAYED:
                rejected_count += 1
                continue
                
            # Rule 3: Importance Floor
            if state.importance < self.confidence_threshold:
                rejected_count += 1
                continue
                
            valid_candidates.append((ep, state))

        if not valid_candidates:
            logger.info(f"  [BELIEF] All {len(candidates)} candidates filtered out (Suppressed/Decayed/LowImp).")
            return None

        # 2. Rank
        # Sort key: (Lifecycle Priority, Importance, Recency)
        # Lifecycle Order: PROMOTED (3) > REINFORCED (2) > CREATED (1)
        
        def lifecycle_score(lc):
            if lc == MemoryLifecycle.PROMOTED: return 3
            if lc == MemoryLifecycle.REINFORCED: return 2
            if lc == MemoryLifecycle.CREATED: return 1
            return 0
            
        ranked = sorted(
            valid_candidates,
            key=lambda x: (
                lifecycle_score(x[1].lifecycle), # Priority 1: Lifecycle
                x[1].importance,                 # Priority 2: Importance
                x[0].timestamp.timestamp() if x[0].timestamp else 0 # Priority 3: Recency
            ),
            reverse=True
        )
        
        winner_ep, winner_state = ranked[0]
        
        # 3. Resolve & Confidence
        conf_level = "HIGH" if winner_state.lifecycle in [MemoryLifecycle.PROMOTED, MemoryLifecycle.REINFORCED] else "MEDIUM"
        
        belief = Belief(
            content=winner_ep.context.raw_text,
            episode_id=str(winner_ep.episode_id),
            confidence=conf_level,
            importance=winner_state.importance,
            source_lifecycle=winner_state.lifecycle
        )
        
        # Log Resolution
        logger.info(f"  [BELIEF] Query Resolved.")
        logger.info(f"     Candidates: {len(candidates)} (Filtered: {rejected_count})")
        logger.info(f"     Selected: {belief.episode_id[:8]}... ({belief.source_lifecycle.value}, Imp:{belief.importance:.2f})")
        logger.info(f"     Confidence: {belief.confidence}")
        
        return belief
