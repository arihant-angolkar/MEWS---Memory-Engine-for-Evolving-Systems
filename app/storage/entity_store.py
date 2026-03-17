import json
from pathlib import Path
from typing import Dict, Optional, List
from app.models.entity import Entity, EntityType

class EntityStore:
    def __init__(self, storage_path: str = "data/entities.jsonl"):
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self._name_index: Dict[str, Entity] = {}
        self._load()

    def _load(self):
        if not self.storage_path.exists():
            return
        
        with open(self.storage_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    try:
                        entity = Entity.model_validate_json(line)
                        self._name_index[entity.name] = entity
                    except Exception:
                        continue
    
    def get_entity_by_name(self, name: str) -> Optional[Entity]:
        return self._name_index.get(name)

    def add_entity(self, entity: Entity) -> Entity:
        """
        Adds an entity if it doesn't exist by name. Returns the existing or new entity.
        Warning: This is a simplified "canonical name" deduplication.
        Real systems need fuzzy matching / entity resolution.
        """
        if entity.name in self._name_index:
            # In a real system we might merge confidence or update types
            return self._name_index[entity.name]
        
        self._name_index[entity.name] = entity
        self._append_to_file(entity)
        return entity

    def _append_to_file(self, entity: Entity):
         # Pydantic v2
        try:
             data = entity.model_dump_json()
        except AttributeError:
             data = entity.json()
        
        with open(self.storage_path, "a", encoding="utf-8") as f:
            f.write(data + "\n")
