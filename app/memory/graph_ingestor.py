import uuid
from typing import List, Tuple
from app.models.episode import Episode, SourceType
from app.models.graph_schema import (
    GraphNode, GraphEdge, EntityNode, EventNode, DecisionNode, OutcomeNode, AgentNode,
    NodeType, EdgeType
)
from app.storage.entity_store import EntityStore
from app.models.entity import EntityType as AppEntityType

class GraphIngestor:
    def __init__(self, entity_store: EntityStore):
        self.entity_store = entity_store

    def ingest_episode(self, episode: Episode) -> Tuple[List[GraphNode], List[GraphEdge]]:
        """
        Converts a single Episode into a set of Graph Nodes and Edges.
        Uses heuristics to determine structure.
        """
        nodes = []
        edges = []
        
        # 1. Create the Central Event Node
        # Every episode corresponds to an Event in the graph (or contains one).
        event_node = EventNode(
            id=str(episode.episode_id),
            event_type=episode.source_type.value,
            timestamp=episode.timestamp,
            confidence=episode.confidence,
            source_episode_ids=[episode.episode_id],
            properties={"raw_text": episode.context.raw_text}
        )
        nodes.append(event_node)
        
        # 2. Link Actors (Entities)
        for actor_id in episode.actors:
            # Look up entity details
            # In a real system, we'd query the EntityStore by ID implies we stored IDs. 
            # Our current EntityStore stores by Name, but returns Entity which has ID.
            # We need a way to find Name by ID?
            # Week 2 EntityStore was simple: self._name_index.
            # Let's assume for this prototype we iterate or have a map.
            # Since EntityStore is lightweight:
            
            actor_entity = None
            for e in self.entity_store._name_index.values():
                if str(e.entity_id) == actor_id:
                    actor_entity = e
                    break
            
            if actor_entity:
                # Create Graph Entity Node
                # Distinguish Agent vs Entity
                if "agent" in actor_entity.name.lower() or actor_entity.type == AppEntityType.TOOL:
                     g_node = AgentNode(
                        id=str(actor_entity.entity_id),
                        label=NodeType.AGENT,
                        agent_id=actor_entity.name, # Use name as ID moniker for now
                        timestamp=episode.timestamp,
                        source_episode_ids=[episode.episode_id],
                        properties={"name": actor_entity.name, "type": actor_entity.type.value}
                     )
                else:
                    g_node = EntityNode(
                        id=str(actor_entity.entity_id),
                        name=actor_entity.name,
                        timestamp=episode.timestamp,
                        source_episode_ids=[episode.episode_id],
                        properties={"type": actor_entity.type.value}
                    )
                nodes.append(g_node)
                
                # Create Edge: Entity -> INVOLVED_IN -> Event
                edge = GraphEdge(
                    source_id=g_node.id,
                    target_id=event_node.id,
                    relation=EdgeType.INVOLVED_IN,
                    timestamp=episode.timestamp,
                    source_episode_ids=[episode.episode_id]
                )
                edges.append(edge)

        # 3. Special Heuristics for Decisions
        if episode.source_type == SourceType.DECISION:
            # Create a separate Decision Node linked to the Event
            decision_id = str(uuid.uuid4())
            decision_node = DecisionNode(
                id=decision_id,
                description=episode.context.raw_text[:50], # Summary
                timestamp=episode.timestamp,
                source_episode_ids=[episode.episode_id]
            )
            nodes.append(decision_node)
            
            # Event -> MADE_DECISION -> Decision
            edge = GraphEdge(
                source_id=event_node.id,
                target_id=decision_node.id,
                relation=EdgeType.MADE_DECISION,
                timestamp=episode.timestamp,
                source_episode_ids=[episode.episode_id]
            )
            edges.append(edge)

        return nodes, edges
