import math
from datetime import datetime
from typing import Optional
from app.models.memory_state import MemoryState, MemoryLifecycle
from app.storage.memory_state_store import MemoryStateStore

class MemoryPolicyEngine:
    def __init__(self, state_store: MemoryStateStore):
        self.state_store = state_store
        

# Policy Constants
BASE_DECAY = 0.05        # 5% decay per hour for unused items
USAGE_DAMPENING = 0.2    # Higher usage reduces decay rate
USAGE_DECAY_FACTOR = 0.95 # Usage heat loss per update cycle
OUTCOME_BOOST = 1.2      # 20% boost on success
OUTCOME_PENALTY = 0.85   # 15% penalty on failure/irrelevance
SUPPRESSION_FACTOR = 0.15 # Massive penalty on correction
IMPORTANCE_FLOOR = 0.03  # Minimum score (Auditability)

class MemoryPolicyEngine:
    def __init__(self, state_store: MemoryStateStore):
        self.state_store = state_store
        
    def process_outcome(self, target_id: str, outcome_type: str):
        """
        Public API: Process an interaction outcome.
        outcome_type: "SUCCESS", "FAILURE", "CORRECTION"
        """
        current = self.state_store.get_latest_state(target_id)
        
        # 1. Update Usage Heat
        # Add heat on access, but cap per event to prevent spamming
        current.effective_usage += 1.0
        current.access_count += 1
        current.last_accessed = datetime.utcnow()
        current.last_outcome = outcome_type
        
        # Week 8: Mark for Delta Scan
        current.last_updated_at = datetime.utcnow()
        
        # 2. Handle Specific Outcomes
        if outcome_type == "CORRECTION":
            current.last_correction_timestamp = datetime.utcnow()
            
        # 3. Recalculate Importance
        new_state = self._calculate_new_state(current, outcome_type)
        
        # 4. Record
        self.state_store.record_state(new_state)
        
    def apply_decay(self, target_id: str):
        """
        Periodic background maintenance.
        """
        current = self.state_store.get_latest_state(target_id)
        # Apply usage cool-down
        current.effective_usage *= USAGE_DECAY_FACTOR 
        new_state = self._calculate_new_state(current, outcome_type="DECAY_CYCLE")
        self.state_store.record_state(new_state)

    def _calculate_new_state(self, state: MemoryState, outcome_type: str) -> MemoryState:
        # Time Delta
        ts = state.timestamp
        if isinstance(ts, str): ts = datetime.fromisoformat(ts)
        elif ts is None: ts = datetime.utcnow()
        
        hours_passed = (datetime.utcnow() - ts).total_seconds() / 3600.0
        if hours_passed < 0: hours_passed = 0
        
        # 1. Calculate Decay Rate (Damped by Usage Heat)
        # Usage = 1.0 -> Rate ~100% of Base
        # Usage = 10.0 -> Rate ~13% of Base (Extremely stable)
        effective_decay_rate = BASE_DECAY * math.exp(-USAGE_DAMPENING * state.effective_usage)
        
        # 2. Time Factor
        time_factor = math.exp(-effective_decay_rate * hours_passed)
        
        # 3. Outcome Factor
        outcome_factor = 1.0
        if outcome_type == "SUCCESS":
            outcome_factor = OUTCOME_BOOST
        elif outcome_type == "FAILURE":
            outcome_factor = OUTCOME_PENALTY
        elif outcome_type == "CORRECTION":
            outcome_factor = SUPPRESSION_FACTOR
            
        # 4. New Score Calculation
        old_score = state.importance
        raw_score = old_score * time_factor * outcome_factor
        new_score = max(IMPORTANCE_FLOOR, min(1.0, raw_score))
        
        # Log Math
        print(f"    ⚖️ POLICY: {state.target_id[:8]}... | Evt:{outcome_type}")
        print(f"       Stability: EffUsage {state.effective_usage:.1f} -> DecayRate {effective_decay_rate:.4f}")
        print(f"       Math: {old_score:.3f} * {time_factor:.3f} (Time) * {outcome_factor:.2f} (Outcome) = {new_score:.3f}")

        # 5. Lifecycle Logic
        new_state = state.model_copy()
        new_state.importance = new_score
        new_state.timestamp = datetime.utcnow()
        
        self._check_lifecycle_transitions(new_state)
        
        return new_state

    def _check_lifecycle_transitions(self, state: MemoryState):
        old_lifecycle = state.lifecycle
        
        # SUPPRESSION (Correction Event)
        # Check if we just processed a correction
        if state.last_outcome == "CORRECTION":
             state.lifecycle = MemoryLifecycle.SUPPRESSED
             
        # DECAY (Passive)
        elif state.importance < 0.15 and state.lifecycle != MemoryLifecycle.SUPPRESSED:
             state.lifecycle = MemoryLifecycle.DECAYED
             
        # REINFORCED (High Usage)
        # Must not be suppressed
        elif state.lifecycle not in [MemoryLifecycle.SUPPRESSED]:
             if state.access_count >= 3 and state.importance > 0.6:
                 current_lc = state.lifecycle
                 # Upgrade to REINFORCED if strictly better
                 if current_lc in [MemoryLifecycle.CREATED, MemoryLifecycle.DECAYED]:
                     state.lifecycle = MemoryLifecycle.REINFORCED

        # PROMOTION (Semantic Graduation)
        # Strict Rules: Stable, High Conf, Clean Record
        if state.lifecycle == MemoryLifecycle.REINFORCED:
             is_stable = state.effective_usage > 5.0
             is_high_val = state.importance > 0.8
             
             # Clean Record Check
             has_recent_correction = False
             if state.last_correction_timestamp:
                 delta = (datetime.utcnow() - state.last_correction_timestamp).total_seconds()
                 if delta < 86400: # 24h
                     has_recent_correction = True
                     
             if is_stable and is_high_val and not has_recent_correction:
                 state.lifecycle = MemoryLifecycle.PROMOTED

        # Log Transition
        if old_lifecycle != state.lifecycle:
            print(f"       🔄 LIFECYCLE: {old_lifecycle} -> {state.lifecycle}")
            
    # Compatibility Wrappers for old code usage
    def record_access(self, target_id: str, outcome: str="SUCCESS"):
        self.process_outcome(target_id, outcome)
        
    def suppress_memory(self, target_id: str, reason: str = ""):
        self.process_outcome(target_id, "CORRECTION")

