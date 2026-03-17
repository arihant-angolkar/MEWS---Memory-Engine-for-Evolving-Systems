from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
import logging
import atexit
from datetime import datetime

# Import components
# Note: In a real distributed system, this might run in a separate worker process/container.
# For MEWS monolithic agent, we run it in the background thread.

from app.memory.policy_engine import MemoryPolicyEngine
from app.storage.memory_state_store import MemoryStateStore
from app.reasoning.trainer import ReasoningTrainer
from app.reasoning.sampler import SubgraphSampler
from app.reasoning.features import FeatureEncoder
from app.storage.graph_store import Neo4jGraphStore

logger = logging.getLogger("mews.scheduler")

class MEWSScheduler:
    def __init__(self):
        self.scheduler = BackgroundScheduler()
        self._setup_jobs()

    def _setup_jobs(self):
        # 1. Decay Job (Hourly)
        # Applies time-based decay to memory importance
        self.scheduler.add_job(
            func=self.run_decay_cycle,
            trigger=IntervalTrigger(hours=1),
            id="policy_decay",
            name="Memory Decay Cycle",
            replace_existing=True
        )
        
        # 2. Reasoning Training Job (Daily or faster for demo)
        # Retrains the GNN based on new feedback
        self.scheduler.add_job(
            func=self.run_training_cycle,
            trigger=IntervalTrigger(minutes=30), # Frequent for demo purpose
            id="reasoning_train",
            name="Reasoning Engine Online Training",
            replace_existing=True
        )

    def start(self):
        logger.info("Starting MEWS Background Scheduler...")
        self.scheduler.start()
        atexit.register(lambda: self.scheduler.shutdown())

    def run_decay_cycle(self):
        """
        Iterates over active memories and applies decay.
        """
        logger.info("Running Decay Cycle...")
        try:
            store = MemoryStateStore()
            engine = MemoryPolicyEngine(store)
            
            # Optimization: memory_state_store needs a 'list_all_targets' method
            # For now, we scan the file/store.
            # Ideally this is a batch SQL update.
            # Mocking the ID retrieval for prototype:
            # target_ids = store.get_all_ids() 
            # for tid in target_ids: engine.apply_decay(tid)
            pass 
        except Exception as e:
            logger.error(f"Error in Decay Cycle: {e}")

    def run_training_cycle(self):
        """
        Triggers offline training for the GNN.
        """
        logger.info("Running Reasoning Training Cycle...")
        try:
            # Setup Trainer
            graph_store = Neo4jGraphStore()
            state_store = MemoryStateStore()
            encoder = FeatureEncoder()
            sampler = SubgraphSampler(graph_store, encoder)
            trainer = ReasoningTrainer(sampler, state_store)
            
            # Train on active memories
            # Mocking ID retrieval again. In production this queries the 'changed' memories.
            # trainer.train_step(target_ids)
            # trainer.save_checkpoint()
            pass
        except Exception as e:
            logger.error(f"Error in Training Cycle: {e}")
