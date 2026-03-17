import uuid
from datetime import datetime, timedelta
from typing import List, Dict, Any, Tuple
from app.models.episode import Episode, EpisodeContext, SourceType
from app.models.collaboration import MemoryScope

class SeedDataGenerator:
    """
    Generates 'Golden Scenarios' (synthetic data with known patterns).
    """
    
    @staticmethod
    def generate_meeting_series(topic: str, num_meetings: int) -> List[Episode]:
        """
        Generates a sequence of meetings about a topic.
        Metadata mimics time progression.
        """
        episodes = []
        base_time = datetime.utcnow() - timedelta(days=num_meetings)
        
        for i in range(num_meetings):
            ep_time = base_time + timedelta(days=i)
            text = f"Meeting #{i+1} regarding {topic}. We discussed progress. "
            if i < 2:
                text += "We are struggling with the legacy database."
            else:
                text += "We migrated to the new schema and performance improved."
                
            ep = Episode(
                source_type=SourceType.MEETING,
                context=EpisodeContext(raw_text=text, metadata={"topic": topic}),
                scope="GLOBAL",
                author_agent_id="agent_scribe",
                timestamp=ep_time
            )
            episodes.append(ep)
        return episodes

    @staticmethod
    def generate_decision_outcomes() -> List[Tuple[Episode, str, float]]:
        """
        Generates pairs of (Decision Episode, Outcome Result, Outcome Score).
        Pattern: Using 'legacy_api' -> Fail. Using 'v2_api' -> Success.
        """
        data = []
        
        # 1. Failure Case
        ep_fail = Episode(
            source_type=SourceType.DECISION,
            context=EpisodeContext(raw_text="Decision: Use legacy_api for the new feature.", metadata={"decision_key": "use_legacy"}),
            scope="GLOBAL",
            author_agent_id="agent_dev",
            timestamp=datetime.utcnow() - timedelta(days=10)
        )
        data.append((ep_fail, "latency_spike_error", 0.1))
        
        # 2. Success Case
        ep_success = Episode(
             source_type=SourceType.DECISION,
             context=EpisodeContext(raw_text="Decision: Use v2_api for the new feature.", metadata={"decision_key": "use_v2"}),
             scope="GLOBAL",
             author_agent_id="agent_arch",
             timestamp=datetime.utcnow() - timedelta(days=2)
        )
        data.append((ep_success, "performance_optimal", 0.95))
        
        return data

    @staticmethod
    def generate_conflict_scenario() -> List[Episode]:
        """
        Generates two episodes from different agents that contradict.
        """
        ep1 = Episode(
            source_type=SourceType.CHAT,
            context=EpisodeContext(raw_text="The server is located in us-east-1.", metadata={"fact": "server_location"}),
            scope="AGENT_PRIVATE",
            author_agent_id="agent_A",
            confidence=0.9
        )
        
        ep2 = Episode(
            source_type=SourceType.CHAT,
            context=EpisodeContext(raw_text="The server is located in eu-west-1.", metadata={"fact": "server_location"}),
            scope="AGENT_PRIVATE",
            author_agent_id="agent_B",
            confidence=0.85
        )
        
        return [ep1, ep2]
