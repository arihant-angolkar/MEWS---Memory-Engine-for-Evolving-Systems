from qdrant_client import QdrantClient
from qdrant_client.http import models
import os
import uuid
from typing import List, Tuple
from app.models.semantic_memory import SemanticMemory

class QdrantVectorStore:
    def __init__(self, collection_name: str = "mews_memory"):
        self.collection_name = collection_name
        
        # Check environment for Qdrant URL
        # For demo on bare metal, use local file-based storage or in-memory
        qdrant_url = os.getenv("QDRANT_URL", "http://localhost:6333")
        
        try:
             self.client = QdrantClient(url=qdrant_url, timeout=30.0)
             # Quickly test connection (get collections)
             self.client.get_collections()
             print(f"✅ Connected to Qdrant at {qdrant_url}")
        except Exception as e:
             print(f"⚠️ Could not connect to Qdrant at {qdrant_url} ({e}). Falling back to in-memory.")
             self.client = QdrantClient(":memory:")
             
        # Ensure collection exists
        # 384 dim defaults to common small embedding models (all-MiniLM-L6-v2)
        # 768 or 1536 for larger models. MEWS EmbeddingService uses 'all-MiniLM-L6-v2' (384) by default assumption/library default.
        # We need to match EmbeddingService. Let's assume 384 for now.
        EMBEDDING_DIM = 384 
        
        try:
             self.client.get_collection(collection_name)
        except Exception:
             self.client.create_collection(
                 collection_name=collection_name,
                 vectors_config=models.VectorParams(size=EMBEDDING_DIM, distance=models.Distance.COSINE)
             )

    def add(self, memory: SemanticMemory):
        """
        Add memory embedding to Qdrant.
        """
        # Metadata payload
        payload = {
            "episode_id": str(memory.episode_id),
            "scope": memory.scope,
            "tags": memory.tags,
            "timestamp": memory.timestamp.isoformat()
        }
        
        point_id = str(memory.memory_id) # Using UUID string as ID
        
        self.client.upsert(
            collection_name=self.collection_name,
            points=[
                models.PointStruct(
                    id=point_id,
                    vector=memory.embedding,
                    payload=payload
                )
            ]
        )

    def search(self, query_vector: List[float], k: int = 5) -> List[Tuple[SemanticMemory, float]]:
        """
        Search for nearest neighbors.
        """
        search_result = self.client.search(
            collection_name=self.collection_name,
            query_vector=query_vector,
            limit=k
        )
        
        results = []
        for hit in search_result:
            # Reconstruct SemanticMemory (Partial)
            # Note: We don't store exact embedding back to memory object here to save BW usually, 
            # but SemanticMemory model requires it. We might just put query vector or zeros, 
            # or rely on the fact that the caller usually needs the *Episode ID*.
            # For correctness, let's put the Hit's vector if available (it isn't by default unless requested).
            
            # We construct a partial object mostly to carry the Episode ID
            mem = SemanticMemory(
                memory_id=uuid.UUID(hit.id) if "-" in str(hit.id) else uuid.uuid4(), # Handle int vs uuid ids
                episode_id=uuid.UUID(hit.payload["episode_id"]),
                embedding=[], # optimization: don't pass back massive vector
                tags=hit.payload.get("tags", []),
                scope=hit.payload.get("scope", "global"),
                timestamp=hit.payload.get("timestamp")
            )
            results.append((mem, hit.score))
            
        return results
