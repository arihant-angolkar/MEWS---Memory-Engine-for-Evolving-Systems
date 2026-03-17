import torch
import numpy as np
from typing import Dict, Any, List
from datetime import datetime
from app.models.graph_schema import NodeType, EdgeType

class FeatureEncoder:
    """
    Encodes raw graph attributes into PyTorch tensors for GNN input.
    Handles embedding lookups for categorical features and normalization for numerical ones.
    """
    
    def __init__(self, embedding_dim: int = 16):
        self.embedding_dim = embedding_dim
        
        # Mappings for categorical features
        self.node_type_map = {t.value: i for i, t in enumerate(NodeType)}
        self.edge_type_map = {t.value: i for i, t in enumerate(EdgeType)}
        
        # Initialize Embedding layers (random for now, could be pretrained)
        # +1 for unknown types
        self.node_embedding = torch.nn.Embedding(len(NodeType) + 1, embedding_dim)
        self.edge_embedding = torch.nn.Embedding(len(EdgeType) + 1, embedding_dim)

    def encode_node_features(self, nodes: List[Dict[str, Any]]) -> torch.Tensor:
        """
        Constructs node feature matrix X [num_nodes, feature_dim].
        Features: 
        - [0:emb] Node Type Embedding
        - [emb] Confidence
        - [emb+1] Usage (log normalized)
        - [emb+2] Heuristic Importance
        - [emb+3] Recency (hours, normalized)
        """
        features_list = []
        
        now = datetime.utcnow()
        
        for node in nodes:
            # 1. Type Embedding
            type_str = node.get("label", "Entity")
            type_idx = self.node_type_map.get(type_str, len(self.node_type_map))
            type_emb = self.node_embedding(torch.tensor(type_idx))
            
            # 2. Numerical Features
            confidence = float(node.get("confidence", 1.0))
            
            # Usage (mocked or retrieved from properties if available)
            usage = float(node.get("properties", {}).get("access_count", 0))
            usage_norm = np.log1p(usage) # Log scaling
            
            # Importance (heuristic)
            importance = float(node.get("properties", {}).get("importance", 0.5))
            
            # Recency
            ts_str = node.get("timestamp")
            if ts_str:
                if isinstance(ts_str, str):
                    ts = datetime.fromisoformat(ts_str)
                else:
                    ts = ts_str
                delta_hours = (now - ts).total_seconds() / 3600.0
                recency_norm = 1.0 / (1.0 + delta_hours) # 1.0 = now, -> 0.0 as time passes
            else:
                recency_norm = 0.0

            # Concat
            # [embedding_dim] + [4]
            numerical = torch.tensor([confidence, usage_norm, importance, recency_norm])
            
            combined = torch.cat([type_emb, numerical])
            features_list.append(combined)
            
        return torch.stack(features_list)

    def encode_edge_features(self, edges: List[Dict[str, Any]]) -> torch.Tensor:
        """
        Constructs edge feature matrix E [num_edges, feature_dim].
        """
        features_list = []
        
        for edge in edges:
            # 1. Type Embedding
            type_str = edge.get("relation", "INVOLVED_IN")
            type_idx = self.edge_type_map.get(type_str, len(self.edge_type_map))
            type_emb = self.edge_embedding(torch.tensor(type_idx))
            
            # 2. Confidence
            confidence = float(edge.get("confidence", 1.0))
            
            # Concat
            numerical = torch.tensor([confidence])
            combined = torch.cat([type_emb, numerical])
            features_list.append(combined)
            
        return torch.stack(features_list)
