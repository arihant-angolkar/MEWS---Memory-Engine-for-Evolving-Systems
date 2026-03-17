import torch
import torch.optim as optim
import torch.nn.functional as F
import os
import logging
from typing import List

from app.reasoning.sampler import SubgraphSampler
from app.reasoning.model import MemoryKGAT
from app.storage.memory_state_store import MemoryStateStore
from app.models.memory_state import MemoryLifecycle

logger = logging.getLogger("mews.kgat")

class KGATTrainer:
    """
    Offline training pipeline for the Reasoning Engine.
    Uses 'Weak Supervision' signals from Policy Engine.
    """
    def __init__(self, sampler: SubgraphSampler, state_store: MemoryStateStore, checkpoint_dir: str = "models"):
        self.sampler = sampler
        self.state_store = state_store
        
        # Hyperparams matching Engine
        self.feature_dim = sampler.encoder.embedding_dim + 4 
        self.hidden_dim = 32
        self.output_dim = 16 
        
        self.model = MemoryKGAT(self.feature_dim, self.hidden_dim, self.output_dim)
        self.optimizer = optim.Adam(self.model.parameters(), lr=0.005)
        
        self.checkpoint_dir = checkpoint_dir
        if not os.path.exists(checkpoint_dir):
            os.makedirs(checkpoint_dir)
            
        self.load_checkpoint()

    def train_epoch(self, target_node_ids: List[str]) -> float:
        """
        Runs one epoch on the provided target nodes (Incremental Training).
        """
        self.model.train()
        total_loss = 0
        count = 0
        
        logger.info(f"[KGAT] Starting epoch on {len(target_node_ids)} nodes.")
        
        for tid in target_node_ids:
            # 1. Get Label
            state = self.state_store.get_latest_state(tid)
            if not state: continue
            
            # Label Logic
            # PROMOTED/REINFORCED -> 1.0
            # SUPPRESSED -> 0.0
            # CREATED -> 0.5 (Neutral)
            label_val = 0.5
            if state.lifecycle == MemoryLifecycle.SUPPRESSED:
                label_val = 0.0
            elif state.lifecycle in [MemoryLifecycle.PROMOTED, MemoryLifecycle.REINFORCED]:
                label_val = 1.0
                
            target = torch.tensor([label_val], dtype=torch.float)
            
            # 2. Sample Subgraph
            data = self.sampler.fetch_k_hop_subgraph(tid, k=2)
            if data.x is None or data.num_nodes == 0:
                continue
                
            # 3. Forward
            self.optimizer.zero_grad()
            node_scores, _ = self.model(data.x, data.edge_index, data.edge_attr)
            
            # Assume target is at index 0 (heuristic matching sampler)
            pred = node_scores[0]
            
            loss = F.mse_loss(pred, target)
            loss.backward()
            self.optimizer.step()
            
            total_loss += loss.item()
            count += 1
            
        avg_loss = total_loss / count if count > 0 else 0.0
        logger.info(f"[KGAT] Epoch complete. Avg Loss: {avg_loss:.4f} (Batches: {count})")
        return avg_loss

    def save_checkpoint(self, name: str = "kgat_checkpoint.pt"):
        path = os.path.join(self.checkpoint_dir, name)
        torch.save(self.model.state_dict(), path)
        logger.info(f"[KGAT] Checkpoint saved: {path}")
        
    def load_checkpoint(self, name: str = "kgat_checkpoint.pt"):
        path = os.path.join(self.checkpoint_dir, name)
        if os.path.exists(path):
            try:
                self.model.load_state_dict(torch.load(path))
                logger.info(f"[KGAT] Checkpoint loaded: {path}")
            except Exception as e:
                logger.warning(f"[KGAT] Failed to load checkpoint: {e}")
