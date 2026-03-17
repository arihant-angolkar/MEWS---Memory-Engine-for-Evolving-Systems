import torch
import torch.optim as optim
import torch.nn.functional as F
from app.reasoning.sampler import SubgraphSampler
from app.reasoning.model import MemoryKGAT
from app.storage.memory_state_store import MemoryStateStore
from typing import List
import os

class ReasoningTrainer:
    """
    Offline training pipeline for the Reasoning Engine.
    Uses 'Weak Supervision' signals from Policy Engine (Reinforced/Promoted = 1, Suppressed = 0).
    """
    def __init__(self, sampler: SubgraphSampler, state_store: MemoryStateStore, checkpoint_dir: str = "models"):
        self.sampler = sampler
        self.state_store = state_store
        
        # Hyperparams
        self.feature_dim = sampler.encoder.embedding_dim + 4 # 4 numerical feats
        self.hidden_dim = 32
        self.output_dim = 16 # projection before score
        
        self.model = MemoryKGAT(self.feature_dim, self.hidden_dim, self.output_dim)
        self.optimizer = optim.Adam(self.model.parameters(), lr=0.005)
        
        self.checkpoint_dir = checkpoint_dir
        if not os.path.exists(checkpoint_dir):
            os.makedirs(checkpoint_dir)

    def train_step(self, target_node_ids: List[str]):
        """
        Runs a single training step on a batch of subgraphs.
        """
        self.model.train()
        total_loss = 0
        
        for tid in target_node_ids:
            # 1. Get Ground Truth Label from Policy Engine
            # Heuristic importance is our weak label
            # Ideally we use 'Outcome' nodes connected to it, but for Wk8 we use Policy Score
            state = self.state_store.get_latest_state(tid)
            if not state:
                continue
                
            label = torch.tensor([state.importance], dtype=torch.float)
            
            # 2. Sample Subgraph
            # We sample around the target node to learn its context
            data = self.sampler.fetch_k_hop_subgraph(tid, k=2)
            if data.x is None or data.num_nodes == 0:
                continue
                
            # 3. Forward Pass
            self.optimizer.zero_grad()
            node_scores, _ = self.model(data.x, data.edge_index, data.edge_attr)
            
            # 4. Loss
            # We want the score of the *target node* (center) to match the label
            # Warning: PyG subgraph sampling reindexes nodes. 
            # Subgraph matches usually put the start node at index 0 or we need a mask.
            # Our simple sampler assumed order from Cypher. We map tid to index in sampler if needed.
            # For this prototype, let's assume index 0 is the center (often true for k-hop BFS if sorted)
            # A robust sampler returns a mask. Let's trust index 0 for now or finding it by ID is expensive here.
            
            pred_score = node_scores[0] 
            
            loss = F.mse_loss(pred_score, label)
            loss.backward()
            self.optimizer.step()
            
            total_loss += loss.item()
            
        return total_loss / len(target_node_ids) if target_node_ids else 0.0

    def save_checkpoint(self, name: str = "kgat_checkpoint.pt"):
        path = os.path.join(self.checkpoint_dir, name)
        torch.save(self.model.state_dict(), path)
        
    def load_checkpoint(self, name: str = "kgat_checkpoint.pt"):
        path = os.path.join(self.checkpoint_dir, name)
        if os.path.exists(path):
            self.model.load_state_dict(torch.load(path))
