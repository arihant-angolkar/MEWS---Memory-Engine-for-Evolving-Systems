import json
import os
from typing import List, Optional
from uuid import UUID
from datetime import datetime
from pathlib import Path
from app.models.episode import Episode

class EpisodeStore:
    """
    Append-only storage for Episodes.
    Currently uses local filesystem JSONL (JSON Lines) format.
    """
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.file_path = self.data_dir / "episodes.jsonl"

    def _serialize_datetime(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        raise TypeError(f"Type {type(obj)} not serializable")

    def add_episode(self, episode: Episode) -> None:
        """
        Appends an episode to the store.
        Strictly append-only: opens file in 'a' mode.
        """
        # Ensure episode is valid model
        data = episode.model_dump()
        
        # Serialize to JSON string with newline
        json_line = json.dumps(data, default=self._serialize_datetime) + "\n"
        
        with open(self.file_path, "a", encoding="utf-8") as f:
            f.write(json_line)

    def get_episode(self, episode_id: UUID) -> Optional[Episode]:
        """
        Retrieves a single episode by ID.
        Note: This is O(N) for now in file storage. 
        """
        if not self.file_path.exists():
            return None

        # Linear scan (inefficient for large data, but fine for week 1 prototype)
        with open(self.file_path, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                data = json.loads(line)
                if data.get("episode_id") == str(episode_id):
                    return Episode(**data)
        return None

    def list_episodes(self, limit: int = 100) -> List[Episode]:
        """
        Returns latest N episodes.
        """
        if not self.file_path.exists():
            return []
            
        episodes = []
        # Read lines
        with open(self.file_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            
        # Parse latest N lines
        for line in lines[-limit:]:
            if line.strip():
                try:
                    data = json.loads(line)
                    episodes.append(Episode(**data))
                except json.JSONDecodeError:
                    continue # Skip corrupt lines
        
        return episodes
