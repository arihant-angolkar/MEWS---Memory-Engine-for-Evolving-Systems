import json
import os
from typing import List, Dict, Optional
from datetime import datetime
from app.models.memory_state import MemoryState, MemoryLifecycle

class MemoryStateStore:
    """
    Append-only store for Memory State snapshots.
    persists to memory_states.jsonl
    """
    def __init__(self, storage_dir: str = "data"):
        self.storage_dir = storage_dir
        self.file_path = os.path.join(storage_dir, "memory_states.jsonl")
        self._ensure_storage()
        
    def _ensure_storage(self):
        if not os.path.exists(self.storage_dir):
            os.makedirs(self.storage_dir)
            
    def record_state(self, state: MemoryState):
        """Append a new state snapshot."""
        with open(self.file_path, "a") as f:
            f.write(state.model_dump_json() + "\n")
            
    def get_latest_state(self, target_id: str) -> Optional[MemoryState]:
        """
        Retrieves the most recent state for a target_id.
        Inefficient O(N) scan for prototype phase - replace with DB later.
        """
        if not os.path.exists(self.file_path):
            return MemoryState(target_id=target_id)
            
        latest_state = None
        # Read file in reverse or just scan all (scan all is safer for order)
        with open(self.file_path, "r") as f:
            for line in f:
                try:
                    data = json.loads(line)
                    if data["target_id"] == target_id:
                        latest_state = MemoryState(**data)
                except:
                    continue
        
        if latest_state:
            return latest_state
        
        # If no state found, return default 'CREATED' state
        return MemoryState(target_id=target_id)

    def get_history(self, target_id: str) -> List[MemoryState]:
        """Get full history of state changes for a target."""
        history = []
        if not os.path.exists(self.file_path):
            return history
            
        with open(self.file_path, "r") as f:
            for line in f:
                try:
                    data = json.loads(line)
                    if data["target_id"] == target_id:
                        history.append(MemoryState(**data))
                except:
                    continue
        return history
