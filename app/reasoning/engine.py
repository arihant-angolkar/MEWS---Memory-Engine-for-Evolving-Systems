import torch
import os
from typing import List, Dict, Any, Tuple
from app.reasoning.model import MemoryKGAT
from app.reasoning.sampler import SubgraphSampler
from app.storage.memory_state_store import MemoryStateStore

class ReasoningEngine:
    """
    Runtime inference engine for the Graph Reasoning layer.
    """
    def __init__(self, sampler: SubgraphSampler, checkpoint_dir: str = "models", model_name: str = "kgat_checkpoint.pt"):
        self.sampler = sampler
        
        # Load Model
        self.feature_dim = sampler.encoder.embedding_dim + 4
        self.hidden_dim = 32
        self.output_dim = 16
        
        self.model = MemoryKGAT(self.feature_dim, self.hidden_dim, self.output_dim)
        
        path = os.path.join(checkpoint_dir, model_name)
        if os.path.exists(path):
            try:
                self.model.load_state_dict(torch.load(path))
                self.model.eval()
                print(f"🧠 Reasoning Engine: Loaded trained KGAT model from {path}")
            except Exception as e:
                print(f"⚠️ Reasoning Engine: Failed to load model: {e}")
        else:
            # If no model yet, we can't really reason.
            print(f"⚠️ Reasoning Engine: No trained model found at {path}. Scores will be random until first Sleep Cycle.")
            self.model.eval()

    def compute_importance(self, target_node_id: str) -> Tuple[float, List[Dict[str, Any]]]:
        """
        Computes the learned importance score for a target node.
        Returns: (score, attention_trace)
        """
        data = self.sampler.fetch_k_hop_subgraph(target_node_id, k=2)
        if data.x is None or data.num_nodes == 0:
            return 0.0, []
            
        with torch.no_grad():
            # Forward pass
            # We need to map target_node_id to the index in the subgraph
            # Sampler as implemented doesn't return the mapping easily (heuristic: idx 0?)
            # For reliability in this prototype, we'll assume the model learns "node at index 0" is target if sampler puts it there.
            # But GAT is permutation equivariant. The score is per node.
            # We want the score for *our* node.
            # Ideally sampler returns `center_idx`.
            # Let's assume index 0 for now as per trainer.
            
            node_scores, (att_edge_index, att_weights) = self.model(data.x, data.edge_index, data.edge_attr)
            
            # Score
            score = node_scores[0].item()
            
            # Trace
            # Extract top attention weights relevant to index 0
            # att_edge_index shape [2, E], att_weights shape [E, heads]
            # We mean alpha weights from the second layer (gat2)? 
            # gat2 returns (edge_index, tuple_of_weights)? No, PyG returns (edge_index, alpha).
            
            # Filter edges pointing TO node 0 (if flow is source->target)
            # GAT aggregates neighbors -> target. So we look for edges where target is 0.
            target_indices = (att_edge_index[1] == 0).nonzero(as_tuple=True)[0]
            
            trace = []
            for idx in target_indices:
                src_idx = att_edge_index[0][idx].item()
                weight = att_weights[idx].mean().item() # Average over heads
                
                # In real app we map src_idx back to real Node ID (stored in sampler metadata if we had it)
                trace.append({
                    "layer": "final",
                    "target_idx": 0,
                    "source_idx": src_idx,
                    "attention": weight
                })
                
            # Sort by attention
            trace.sort(key=lambda x: x["attention"], reverse=True)
            
            return score, trace

    def rank_candidates(self, candidate_ids: List[str]) -> List[Dict[str, Any]]:
        """
        Ranks a list of candidate memory IDs by learned importance.
        """
        ranked = []
        for cid in candidate_ids:
            score, trace = self.compute_importance(cid)
            ranked.append({
                "id": cid,
                "learned_score": score,
                "top_reason": trace[0] if trace else None
            })
            
        ranked.sort(key=lambda x: x["learned_score"], reverse=True)
        return ranked
