from typing import List, Dict, Any
import logging

class MEWSEvaluator:
    """
    Computes metrics for MEWS demonstrations.
    """
    def __init__(self):
        self.metrics_log = []

    def log_metric(self, name: str, value: float, context: Dict[str, Any] = None):
        self.metrics_log.append({
            "metric": name,
            "value": value,
            "context": context or {}
        })
        print(f"[METRIC] {name}: {value:.4f} | {context}")

    def compute_relevance_score(self, retrieved_memories: List[Dict[str, Any]], query_intent: str) -> float:
        """
        Mock semantic relevance scoring. 
        In a real system, this would use an LLM or Cross-Encoder to judge if the memory is relevant to the query.
        For demo, we check if memory 'tags' or 'content' overlap with intent keywords.
        """
        if not retrieved_memories:
            return 0.0
            
        hits = 0
        keywords = set(query_intent.lower().split())
        
        for mem in retrieved_memories:
            # Check overlap
            content = mem.get("content", "").lower()
            if any(k in content for k in keywords):
                hits += 1
                
        return hits / len(retrieved_memories)

    def compute_learning_improvement(self, early_success_rate: float, late_success_rate: float) -> float:
        return late_success_rate - early_success_rate

    def generate_report(self):
        print("\n--- MEWS EVALUATION REPORT ---")
        for m in self.metrics_log:
             print(f"{m['metric']}: {m['value']}")
        print("------------------------------\n")
