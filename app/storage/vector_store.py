import json
import math
from pathlib import Path
from typing import List, Tuple
from app.models.semantic_memory import SemanticMemory

class VectorStore:
    def __init__(self, storage_path: str = "data/vectors.jsonl"):
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self.memories: List[SemanticMemory] = []
        self._load()

    def _load(self):
        if not self.storage_path.exists():
            return
        
        with open(self.storage_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    try:
                        self.memories.append(SemanticMemory.model_validate_json(line))
                    except Exception:
                        continue

    def add(self, memory: SemanticMemory):
        self.memories.append(memory)
        # Append to file
        try:
            data = memory.model_dump_json()
        except AttributeError:
             data = memory.json()
             
        with open(self.storage_path, "a", encoding="utf-8") as f:
            f.write(data + "\n")

    def search(self, query_vector: List[float], k: int = 5) -> List[Tuple[SemanticMemory, float]]:
        """
        Brute-force cosine similarity search.
        Returns list of (memory, score) sorted by score desc.
        """
        if not self.memories:
            return []

        results = []
        for mem in self.memories:
            score = self._cosine_similarity(query_vector, mem.embedding)
            results.append((mem, score))
        
        # Sort by score descending
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:k]

    def _cosine_similarity(self, v1: List[float], v2: List[float]) -> float:
        dot_product = sum(a*b for a, b in zip(v1, v2))
        norm_v1 = sum(a*a for a in v1) ** 0.5
        norm_v2 = sum(b*b for b in v2) ** 0.5
        
        if norm_v1 == 0 or norm_v2 == 0:
            return 0.0
        return dot_product / (norm_v1 * norm_v2)
