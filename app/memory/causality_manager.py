from typing import List, Dict, Any, Optional
from app.storage.graph_store import GraphStore

class CausalityManager:
    """
    Reasoning layer over the Knowledge Graph.
    Provides logic to answer "Why" (causality) and "When" (temporal).
    """
    def __init__(self, graph_store: GraphStore):
        self.graph_store = graph_store

    def trace_cause(self, outcome_id: str) -> List[Dict[str, Any]]:
        """
        Traces the chain of events/decisions that led to an Outcome.
        Outcome <- CAUSED <- Decision <- MADE_DECISION <- Event
        """
        if not self.graph_store.driver:
            return []
            
        query = """
        MATCH (o:Outcome {id: $outcome_id})
        OPTIONAL MATCH (d:Decision)-[:CAUSED]->(o)
        OPTIONAL MATCH (e:Event)-[:MADE_DECISION]->(d)
        RETURN o, d, e
        """
        
        chain = []
        with self.graph_store.driver.session() as session:
            result = session.run(query, {"outcome_id": outcome_id})
            for record in result:
                chain.append({
                    "outcome": record["o"],
                    "decision": record["d"],
                    "event": record["e"]
                })
        return chain

    def trace_timeline(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Reconstructs the linear timeline of events via FOLLOWED_BY edges.
        """
        if not self.graph_store.driver:
            return []
            
        # Basic query: Find events and order by timestamp
        # In a strict graph, we'd follow the chain (e)-[:FOLLOWED_BY]->(next)
        # But global ordering usually suffices for simple display.
        query = """
        MATCH (e:Event)
        RETURN e
        ORDER BY e.timestamp DESC
        LIMIT $limit
        """
        
        timeline = []
        with self.graph_store.driver.session() as session:
            result = session.run(query, {"limit": limit})
            for record in result:
                timeline.append(record["e"])
        return timeline
