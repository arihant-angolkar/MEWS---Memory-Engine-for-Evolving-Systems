import logging
import json
import os
from datetime import datetime
from typing import List

from app.sleep.sleep_state import SleepState
from app.storage.memory_state_store import MemoryStateStore
from app.memory.policy_engine import MemoryPolicyEngine
from app.models.memory_state import MemoryState, MemoryLifecycle
from app.reasoning.kgat_trainer import KGATTrainer
# We also need Sampler dependencies to init Trainer
from app.reasoning.sampler import SubgraphSampler
from app.storage.graph_store import Neo4jGraphStore
from app.reasoning.features import FeatureEncoder

logger = logging.getLogger("mews.sleep")

class SleepEngine:
    def __init__(self, state_store: MemoryStateStore, policy: MemoryPolicyEngine, data_dir: str = "data"):
        self.state_store = state_store
        self.policy = policy
        self.state_file = os.path.join(data_dir, "sleep_state.json")
        self.sleep_state = self._load_state()
        
        # Init Trainer
        # Need to spin up graph store for sampler
        self.graph_store = Neo4jGraphStore() # Might fail if offline, trainer handles graceful?
        self.encoder = FeatureEncoder()
        self.sampler = SubgraphSampler(self.graph_store, self.encoder)
        self.trainer = KGATTrainer(self.sampler, self.state_store) 

    def _load_state(self) -> SleepState:
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, "r") as f:
                    return SleepState(**json.load(f))
            except Exception as e:
                logger.warning(f"Failed to load sleep state: {e}. Starting fresh.")
        return SleepState()

    def _save_state(self):
        with open(self.state_file, "w") as f:
            f.write(self.sleep_state.model_dump_json())

    def run_sleep_cycle(self):
        """
        Main entry point for the Sleep Phase.
        """
        start_time = datetime.utcnow()
        logger.info(f"[SLEEP] Cycle start @ {start_time}")
        
        # 1. Delta Scan
        last_run = self.sleep_state.last_sleep_at
        updated_states = self.state_store.get_states_updated_since(last_run)
        logger.info(f"[SLEEP] Memories scanned: {len(updated_states)} (modified since {last_run})")
        
        if not updated_states:
            logger.info("[SLEEP] No updates found. Skipping cycle.")
            self._finalize_cycle()
            return

        # 2. Consolidation (Graph Edges)
        # TODO: Implement clustering logic here if Neo4j is available.
        # For now, we assume ingestion handled basic edges. Sleep deals with cleanup.
        
        # 3. Training (KGAT)
        # We need to extract IDs from updated states
        updated_ids = [s.target_id for s in updated_states]
        trained_count = 0
        if self.trainer and updated_ids:
             loss = self.trainer.train_epoch(updated_ids)
             # logger.info(f"[SLEEP] KGAT trained on nodes: {len(updated_ids)} | Loss: {loss:.4f}") # Logged inside trainer
             self.trainer.save_checkpoint()
        else:
             logger.info(f"[SLEEP] KGAT Trainer not active or no updates. Skipping.")

        # 4. Promotion (Idempotent)
        promoted_count = 0
        for state in updated_states:
            if self._attempt_promotion(state):
                promoted_count += 1
                
        logger.info(f"[SLEEP] Promotions applied: {promoted_count}")

        # 5. Finalize
        self._finalize_cycle()

    def _attempt_promotion(self, state: MemoryState) -> bool:
        """
        Checks if a memory qualifies for promotion to the Knowledge Graph.
        """
        # Idempotency Check
        if state.promotion_evaluated_at:
            # If checked recently (e.g. < 24h), skip
            # For prototype, we might skip cooldown if we want aggressive testing
            # But prompt asked for cooldown.
             delta = (datetime.utcnow() - state.promotion_evaluated_at).total_seconds()
             if delta < 86400: # 24h
                 return False

        # Mark as evaluated
        state.promotion_evaluated_at = datetime.utcnow()
        self.state_store.record_state(state) # Save the timestamp update

        # Check Eligibility using Policy helper (Need to add this helper to policy)
        # Or implement rules here directly as per Instruction
        # Rules: Imp > 0.85, Conf > 0.9 (mapped to Imp?), No Corrections > 24h
        
        is_eligible = (
            state.importance > 0.85 and 
            state.effective_usage > 5.0 and
            state.lifecycle == MemoryLifecycle.REINFORCED and
            (not state.last_correction_timestamp or 
             (datetime.utcnow() - state.last_correction_timestamp).total_seconds() > 86400)
        )
        
        if is_eligible:
            state.lifecycle = MemoryLifecycle.PROMOTED
            self.state_store.record_state(state)
            return True
            
        return False

    def _finalize_cycle(self):
        self.sleep_state.last_sleep_at = datetime.utcnow()
        self.sleep_state.cycles_completed += 1
        self._save_state()
        logger.info(f"[SLEEP] Cycle end. Total Cycles: {self.sleep_state.cycles_completed}")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    from app.storage.memory_state_store import MemoryStateStore
    from app.memory.policy_engine import MemoryPolicyEngine
    
    # Initialize
    store = MemoryStateStore()
    policy = MemoryPolicyEngine(store)
    
    engine = SleepEngine(store, policy)
    engine.run_sleep_cycle()
