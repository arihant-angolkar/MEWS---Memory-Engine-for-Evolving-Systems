from typing import List, Dict, Any, Tuple
import torch
from torch_geometric.data import Data
from app.storage.graph_store import GraphStore
from app.reasoning.features import FeatureEncoder

class SubgraphSampler:
    """
    Fetches subgraphs from Neo4j and converts them to PyTorch Geometric Data objects.
    """
    def __init__(self, graph_store: GraphStore, feature_encoder: FeatureEncoder):
        self.graph_store = graph_store
        self.encoder = feature_encoder

    def fetch_k_hop_subgraph(self, start_node_id: str, k: int = 2) -> Data:
        """
        Retrieves a k-hop subgraph centered on start_node_id.
        Returns a PyG Data object.
        """
        if not self.graph_store.driver:
             # raise RuntimeError("Graph store driver not initialized")
             # For demo robustness without Neo4j:
             print("Warning: Neo4j not connected. Returning empty subgraph.")
             return Data()

        # 1. Cypher Query for k-hop neighborhood
        # Collecting nodes and edges efficiently
        query = f"""
        MATCH (start {{id: $start_id}})
        CALL apoc.path.subgraphAll(start, {{maxLevel: {k}}})
        YIELD nodes, relationships
        RETURN nodes, relationships
        """
        
        # Fallback if APOC not installed: simple match (less efficient for large K)
        # For prototype, let's assume raw match of paths
        fallback_query = f"""
        MATCH p=(start {{id: $start_id}})-[*1..{k}]-(m)
        RETURN nodes(p) as path_nodes, relationships(p) as path_edges
        """
        
        # Let's use a manual collection strategy to ensure we get unique nodes/edges easily without APOC dependency for now
        # (Safer for minimal envs)
        
        nodes_dict = {} # id -> data
        edges_list = [] # list of data
        
        with self.graph_store.driver.session() as session:
             result = session.run(fallback_query, start_id=start_node_id)
             for record in result:
                 p_nodes = record["path_nodes"]
                 p_edges = record["path_edges"]
                 
                 for n in p_nodes:
                     nodes_dict[n["id"]] = dict(n)
                     
                 for e in p_edges:
                     # Neo4j relationship object needs parsing to get start/end
                     # assuming neo4j driver hydration, but let's be safe
                     # e.start_node and e.end_node might be internal IDs.
                     # We need the 'id' property we set.
                     # The driver returns hydrated objects where we access properties.
                     # But we need to know the 'id' property of the start/end nodes of this specific edge.
                     # This is tricky without returning them explicitly.
                     
                     # Better query to return explicit adjacency list
                     pass
        
        # REVISED STRATEGY: Explicit adjacency return
        # Return all unique nodes and all unique edges with their source/target IDs
        adj_query = f"""
        MATCH (start {{id: $start_id}})-[*0..{k}]-(n)
        WITH collect(distinct n) as all_nodes
        UNWIND all_nodes as node
        OPTIONAL MATCH (node)-[r]-(neighbor)
        WHERE neighbor IN all_nodes
        RETURN node, collect(distinct r) as rels, collect(distinct neighbor) as neighbors
        """
        
        # Actually simpler: Just get all nodes in subgraph, then get all edges between them.
        nodes_list = []
        edge_index_list = [[], []]
        edge_attr_list = []
        
        node_id_to_idx = {}
        
        with self.graph_store.driver.session() as session:
            # 1. Get Nodes
            q_nodes = f"""
            MATCH (start {{id: $start_id}})-[*0..{k}]-(n)
            RETURN distinct n
            """
            res_nodes = session.run(q_nodes, start_id=start_node_id)
            for i, record in enumerate(res_nodes):
                n_data = dict(record["n"])
                nodes_list.append(n_data)
                node_id_to_idx[n_data["id"]] = i
                
            # 2. Get Edges (only between these nodes)
            # This implementation is O(N_subgraph) but fine for small k
            node_ids = list(node_id_to_idx.keys())
            q_edges = """
            MATCH (a)-[r]->(b)
            WHERE a.id IN $ids AND b.id IN $ids
            RETURN a.id, r, b.id
            """
            res_edges = session.run(q_edges, ids=node_ids)
            edge_data_list = []
            for record in res_edges:
                src = record["a.id"]
                dst = record["b.id"]
                r_data = dict(record["r"])
                r_data["relation"] = record["r"].type 
                
                edge_index_list[0].append(node_id_to_idx[src])
                edge_index_list[1].append(node_id_to_idx[dst])
                edge_data_list.append(r_data)

        if not nodes_list:
            return Data()

        # Encode Features
        x = self.encoder.encode_node_features(nodes_list)
        
        if edge_data_list:
            edge_index = torch.tensor(edge_index_list, dtype=torch.long)
            edge_attr = self.encoder.encode_edge_features(edge_data_list)
        else:
            edge_index = torch.empty((2, 0), dtype=torch.long)
            edge_attr = torch.empty((0, self.encoder.embedding_dim + 1)) # +1 for confidence
            
        return Data(x=x, edge_index=edge_index, edge_attr=edge_attr, num_nodes=len(nodes_list))
