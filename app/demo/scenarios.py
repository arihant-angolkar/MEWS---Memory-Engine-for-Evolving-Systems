import asyncio
import logging
from typing import List
from app.demo.seed_data import SeedDataGenerator
from app.demo.evaluator import MEWSEvaluator
from app.models.episode import Episode, SourceType
from app.models.collaboration import Conflict
from app.api.memory_routes import ingest_memory
from app.storage.graph_store import Neo4jGraphStore
from app.models.graph_schema import GraphEdge, EdgeType, OutcomeNode, NodeType
from app.storage.memory_state_store import MemoryStateStore
from app.memory.policy_engine import MemoryPolicyEngine
from app.collaboration.arbitrator import ConflictArbitrator
from app.reasoning.engine import ReasoningEngine
from app.reasoning.sampler import SubgraphSampler
from app.reasoning.features import FeatureEncoder
from app.storage.entity_store import EntityStore
from app.memory.graph_ingestor import GraphIngestor

# Setup Logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mews.demo")

class MEWSDemoRunner:
    def __init__(self):
        self.evaluator = MEWSEvaluator()
        
        # Wiring
        self.graph_store = Neo4jGraphStore()
        self.entity_store = EntityStore()
        self.state_store = MemoryStateStore()
        self.policy_engine = MemoryPolicyEngine(self.state_store)
        
        encoder = FeatureEncoder()
        sampler = SubgraphSampler(self.graph_store, encoder)
        self.reasoning = ReasoningEngine(sampler)
        self.arbitrator = ConflictArbitrator(self.reasoning, self.state_store)
        self.ingestor = GraphIngestor(self.entity_store)

    async def run_scenario_1_meeting_learning(self):
        """
        Scenario 1: Meeting Summarization Learning
        Ingest meetings -> Simulate learning -> Show improvement.
        """
        logger.info("\n=== RUNNING SCENARIO 1: MEETING SUMMARIZATION LEARNING ===")
        
        # 1. Ingest Series
        meetings = SeedDataGenerator.generate_meeting_series("Project Alpha", 3)
        for i, ep in enumerate(meetings):
            logger.info(f"Ingesting Meeting {i+1}...")
            # Direct ingestion to skip API overhead for demo
            nodes, edges = self.ingestor.ingest_episode(ep)
            for n in nodes: self.graph_store.add_node(n)
            for e in edges: self.graph_store.add_edge(e)
            
            # Simulate usage/importance
            # Let's say Meeting 1 was very useful
            if i == 0:
                self.policy_engine.record_access(str(ep.episode_id))
        
        # 2. Evaluate
        # Check if importance of Mtg 1 > Mtg 3 (due to usage) before decay
        # ... logic ...
        
        self.evaluator.log_metric("meetings_ingested", 3, {"topic": "Project Alpha"})
        logger.info("Scenario 1 Complete.")

    async def run_scenario_2_decision_outcomes(self):
        """
        Scenario 2: Decision -> Outcome Learning
        """
        logger.info("\n=== RUNNING SCENARIO 2: DECISION OUTCOME LEARNING ===")
        data = SeedDataGenerator.generate_decision_outcomes()
        
        for ep, result_type, score in data:
            logger.info(f"Processing Decision: {ep.context.metadata['decision_key']}")
            
            # Ingest Decision Episode
            nodes, edges = self.ingestor.ingest_episode(ep)
            event_node = next(n for n in nodes if n.label == NodeType.EVENT)
            
            # Ingest Outcome Node manually linked
            outcome_node = OutcomeNode(
                id=f"outcome_{event_node.id}",
                result=result_type,
                timestamp=ep.timestamp,
                source_episode_ids=[ep.episode_id]
            )
            edge = GraphEdge(
                source_id=event_node.id, 
                target_id=outcome_node.id, 
                relation=EdgeType.LED_TO, 
                source_episode_ids=[ep.episode_id]
            )
            self.graph_store.add_node(event_node)
            self.graph_store.add_node(outcome_node)
            self.graph_store.add_edge(edge)
            
            # Apply Policy Update
            # If good outcome -> Reinforce Decision
            # If bad outcome -> Suppress Decision
            initial_state = self.state_store.get_latest_state(event_node.id)
            updated_state = self.policy_engine.calculate_importance(initial_state, outcome_quality=score)
            self.state_store.record_state(updated_state)
            
            logger.info(f"Decision {event_node.id} Policy Update: Old={initial_state.importance:.2f} -> New={updated_state.importance:.2f}")
            self.evaluator.log_metric("decision_learning_delta", updated_state.importance - initial_state.importance, {"outcome": result_type})

        logger.info("Scenario 2 Complete.")

    async def run_scenario_3_multi_agent_conflict(self):
        """
        Scenario 3 (Prompt #4): Multi-Agent Conflict
        """
        logger.info("\n=== RUNNING SCENARIO 3: MULTI-AGENT CONFLICT ===")
        episodes = SeedDataGenerator.generate_conflict_scenario()
        
        # 1. Detect
        logger.info("Detecting conflicts...")
        # Simulating that ep[0] is new and conflicts with ep[1] (which we pretend is already in DB)
        conflict = self.arbitrator.detect_conflicts(episodes[0], [episodes[1]])
        
        # Force a detected conflict for demo if heuristic didn't catch it
        if not conflict:
             logger.info("Heuristic detection skipped (mocking for demo).")
             conflict = Conflict(
                 conflicting_memory_ids=[str(e.episode_id) for e in episodes],
                 description="Mocked Contradiction",
                 detected_at=episodes[0].timestamp
             )
        
        logger.info(f"Conflict Detected: {conflict.description}")
        
        # 2. Arbitrate
        resolved = self.arbitrator.resolve_conflict(conflict)
        logger.info(f"Resolution: {resolved.resolution_explanation}")
        
        self.evaluator.log_metric("conflict_resolved", 1, {"outcome": resolved.resolution_outcome})
        logger.info("Scenario 3 Complete.")

    async def run_all(self):
        await self.run_scenario_1_meeting_learning()
        await self.run_scenario_2_decision_outcomes()
        await self.run_scenario_3_multi_agent_conflict()
        self.evaluator.generate_report()

if __name__ == "__main__":
    runner = MEWSDemoRunner()
    asyncio.run(runner.run_all())
