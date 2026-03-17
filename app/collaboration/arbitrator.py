from typing import List, Optional
from datetime import datetime
import uuid
import logging

from app.models.collaboration import Conflict, ConflictStatus, ArbitrationVote, MemoryScope
from app.models.episode import Episode
from app.reasoning.engine import ReasoningEngine
from app.storage.memory_state_store import MemoryStateStore

# Configure logger
logger = logging.getLogger("mews.arbitrator")

from sentence_transformers import CrossEncoder
import os

class ConflictArbitrator:
    """
    Arbitrates conflicts between agents over memory.
    Uses the Reasoning Engine to weight votes by learned importance.
    """
    def __init__(self, reasoning_engine: ReasoningEngine, state_store: MemoryStateStore):
        self.reasoning = reasoning_engine
        self.state_store = state_store
        # Load NLI Model (Lazy load or init here)
        # Using a small, fast model
        try:
             self.nli_model = CrossEncoder('cross-encoder/nli-distilroberta-base')
        except Exception as e:
             logger.warning(f"Could not load NLI model: {e}. Conflict detection will be heuristic.")
             self.nli_model = None

    def detect_conflicts(self, new_episode: Episode, candidate_matches: List[Episode]) -> Optional[Conflict]:
        """
        Detects if a new episode conflicts with existing memories using NLI.
        """
        # 1. Explicit Flag (Legacy)
        contradiction_id = new_episode.context.metadata.get("contradicts_memory_id")
        if contradiction_id:
             return Conflict(
                 conflicting_memory_ids=[str(new_episode.episode_id), contradiction_id],
                 description=f"Explicit contradiction flagged by agent {new_episode.author_agent_id}",
                 status=ConflictStatus.DETECTED
             )
        
        # 2. NLI Based Detection
        if not self.nli_model or not candidate_matches:
            return None
            
        # Compare new_episode.raw_text against candidates
        # We only check 'GLOBAL' candidates or 'AGENT_PRIVATE' from *other* agents
        for candidate in candidate_matches:
            # Skip self-contradiction for now?
            if candidate.author_agent_id == new_episode.author_agent_id:
                continue
                
            # Prepare pairs: (sentence1, sentence2)
            # NLI output: [contradiction, entailment, neutral] (order depends on specific model, usually [0,1,2] or similar)
            # For 'cross-encoder/nli-distilroberta-base':
            # Label mapping: ['contradiction', 'entailment', 'neutral']
            
            scores = self.nli_model.predict([(new_episode.context.raw_text, candidate.context.raw_text)])
            # Argmax or threshold
            # scores is logits. 
            # label_mapping = ['contradiction', 'entailment', 'neutral']
            contradiction_score = scores[0][0]
            entailment_score = scores[0][1]
            
            # Simple logic: If contradiction > entailment and contradiction > 0 (logit), it's a conflict
            if contradiction_score > entailment_score and contradiction_score > 0:
                 return Conflict(
                     conflicting_memory_ids=[str(new_episode.episode_id), str(candidate.episode_id)],
                     description=f"Semantic Contradiction Detected (NLI Score: {contradiction_score:.2f})",
                     status=ConflictStatus.DETECTED
                 )
        
        return None

    def resolve_conflict(self, conflict: Conflict) -> Conflict:
        """
        Resolves a detected conflict using weighted voting.
        """
        conflict.status = ConflictStatus.UNDER_ARBITRATION
        
        # 1. Gather Votes (Simulated)
        # In a real multi-agent system, we'd broadcast a "Request for Vote" to agents.
        # Here we simulate agents casting votes based on the Reasoning Engine's score of each memory.
        
        scores = {}
        for mem_id in conflict.conflicting_memory_ids:
            # Ask the Brain: "How important is this memory?"
            score, _ = self.reasoning.compute_importance(mem_id)
            scores[mem_id] = score
            
            # Simulated Agent Vote
            # An agent "votes" for the memory if it has high importance to the system
            conflict.votes.append(ArbitrationVote(
                agent_id="system_arbitrator",
                vote_type="keep",
                weight=score,
                reasoning=f"Learned importance score: {score:.3f}"
            ))
            
        # 2. Decision Logic
        # Usage-weighted preference: The memory with higher score wins.
        # Unless the margin is small, then keep both as 'Unresolved/Competing'.
        
        sorted_ids = sorted(scores.keys(), key=lambda k: scores[k], reverse=True)
        winner = sorted_ids[0]
        runner_up = sorted_ids[1] if len(sorted_ids) > 1 else None
        
        margin = scores[winner] - (scores[runner_up] if runner_up else 0)
        
        if margin > 0.1:
            conflict.resolution_outcome = winner
            conflict.resolution_explanation = f"Memory {winner} has significantly higher learned importance (margin {margin:.2f})."
            conflict.status = ConflictStatus.RESOLVED
        else:
            conflict.resolution_outcome = "both_retained"
            conflict.resolution_explanation = "Confidence margin too low to discard either. Both retained as competing hypotheses."
            conflict.status = ConflictStatus.RESOLVED # Technically resolved to "Keep Context"
            
        return conflict

    def propose_promotion(self, memory_id: str, proposer_agent_id: str) -> bool:
        """
        Gatekeeper for promoting AGENT_PRIVATE -> GLOBAL.
        """
        # 1. Check Importance
        score, _ = self.reasoning.compute_importance(memory_id)
        
        # 2. Threshold
        # If the system (GNN) agrees it's important (> 0.7), allow promotion.
        if score > 0.7:
            logger.info(f"Promotion APPROVED for {memory_id} (Score: {score:.2f})")
            return True
            
        logger.info(f"Promotion DENIED for {memory_id} (Score: {score:.2f})")
        return False
