import torch
import torch.nn.functional as F
from torch_geometric.nn import GATv2Conv
from torch.nn import Linear

class MemoryKGAT(torch.nn.Module):
    """
    Knowledge Graph Attention Network for Memory Reasoning.
    Learns importance scores for nodes and attention weights for edges.
    """
    def __init__(self, in_channels: int, hidden_channels: int, out_channels: int, heads: int = 2):
        super().__init__()
        
        # 1. GAT Layers
        # usage of edge_dim allows us to incorporate edge features (Type, Confidence, Time)
        self.gat1 = GATv2Conv(in_channels, hidden_channels, heads=heads, edge_dim=in_channels, concat=True)
        
        # Output layer (1 head for final score)
        # Input dim is hidden_channels * heads because of concatenation
        self.gat2 = GATv2Conv(hidden_channels * heads, out_channels, heads=1, edge_dim=in_channels, concat=False)
        
        # 2. Score Head
        # Projects final node embedding to a scalar Importance Score
        self.score_head = Linear(out_channels, 1)

    def forward(self, x, edge_index, edge_attr):
        """
        Forward pass.
        Returns:
        - node_scores: [num_nodes, 1] (Learned Importance)
        - attention_weights: Tuple context for explainability (from last layer)
        """
        
        # Layer 1
        # return_attention_weights=True by default returns (edge_index, alpha)
        # We handle it carefully if we want to extract them for explainability
        
        x = self.gat1(x, edge_index, edge_attr=edge_attr)
        x = F.elu(x)
        
        # Layer 2
        # We capture attention weights here for explainability
        # output is (edge_index, attention_weights)
        x, (att_edge_index, att_weights) = self.gat2(x, edge_index, edge_attr=edge_attr, return_attention_weights=True)
        
        # Final Node Embeddings -> Scalar Score
        node_scores = torch.sigmoid(self.score_head(x))
        
        return node_scores, (att_edge_index, att_weights)
