import os
import logging
from typing import List, Optional, Any, Dict
from app.models.graph_schema import GraphNode, GraphEdge
from uuid import UUID

logger = logging.getLogger("mews.graph")

class GraphStore:
    def add_node(self, node: GraphNode):
        raise NotImplementedError

    def add_edge(self, edge: GraphEdge):
        raise NotImplementedError

    def close(self):
        pass

class Neo4jGraphStore(GraphStore):
    def __init__(self, uri: str = "neo4j+s://52e4b38a.databases.neo4j.io", auth: tuple = ("neo4j", "RNpxU6MM7L3lo85aHvnHI2CqPI7-pGS8D7FuEuJ3sik")):
        self.driver = None
        try:
            from neo4j import GraphDatabase
            self.driver = GraphDatabase.driver(uri, auth=auth)
            # Verify connectivity
            self.driver.verify_connectivity()
            logger.info("Connected to Neo4j.")
        except ImportError:
            logger.warning("neo4j driver not installed. Graph features will be disabled.")
        except Exception as e:
            logger.warning(f"Could not connect to Neo4j at {uri}: {e}. Graph features will be disabled.")
            self.driver = None

    def close(self):
        if self.driver:
            self.driver.close()

    def add_node(self, node: GraphNode):
        if not self.driver:
            return

        query = f"""
        MERGE (n:{node.label.value} {{id: $id}})
        ON CREATE SET 
            n.timestamp = $timestamp,
            n.confidence = $confidence,
            n.source_episode_ids = $source_episode_ids,
            n += $properties
        ON MATCH SET
            n.source_episode_ids =  n.source_episode_ids + [x IN $source_episode_ids WHERE NOT x IN n.source_episode_ids]
        """
        
        # Merge specialized fields into properties for simplicity in this universal handler
        # In a real system, we'd have specialized queries per label
        props = node.properties.copy()
        # Add basic fields specific to subtypes if they exist
        if hasattr(node, "name"): props["name"] = node.name
        if hasattr(node, "result"): props["result"] = node.result
        if hasattr(node, "description"): props["description"] = node.description
        if hasattr(node, "agent_id"): props["agent_id"] = node.agent_id
        if hasattr(node, "event_type"): props["event_type"] = node.event_type

        params = {
            "id": node.id,
            "timestamp": node.timestamp.isoformat(),
            "confidence": node.confidence,
            "source_episode_ids": [str(uid) for uid in node.source_episode_ids],
            "properties": props
        }

        with self.driver.session() as session:
            session.run(query, params)

    def add_edge(self, edge: GraphEdge):
        if not self.driver:
            return

        # MERGE relationship
        # Note: We match nodes by ID. They must exist. 
        # Ideally, we MERGE nodes here too to be safe, but let's assume nodes are added first.
        query = f"""
        MATCH (source {{id: $source_id}})
        MATCH (target {{id: $target_id}})
        MERGE (source)-[r:{edge.relation.value}]->(target)
        ON CREATE SET
            r.timestamp = $timestamp,
            r.confidence = $confidence,
            r.source_episode_ids = $source_episode_ids,
            r += $properties
        ON MATCH SET
             r.source_episode_ids = r.source_episode_ids + [x IN $source_episode_ids WHERE NOT x IN r.source_episode_ids]
        """
        
        params = {
            "source_id": edge.source_id,
            "target_id": edge.target_id,
            "timestamp": edge.timestamp.isoformat(),
            "confidence": edge.confidence,
            "source_episode_ids": [str(uid) for uid in edge.source_episode_ids],
            "properties": edge.properties
        }

        with self.driver.session() as session:
            session.run(query, params)
