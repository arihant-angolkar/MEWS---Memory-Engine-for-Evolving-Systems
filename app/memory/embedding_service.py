from sentence_transformers import SentenceTransformer
from typing import List

class EmbeddingService:
    """
    Service for generating embeddings using SentenceTransformers.
    """
    def __init__(self, model_name: str = 'all-MiniLM-L6-v2'):
        # 384 dimensions for all-MiniLM-L6-v2
        self.model = SentenceTransformer(model_name)
        self.dimension = 384

    def generate_embedding(self, text: str) -> List[float]:
        """
        Generates a dense vector embedding for the input text.
        """
        embedding = self.model.encode(text)
        return embedding.tolist()
