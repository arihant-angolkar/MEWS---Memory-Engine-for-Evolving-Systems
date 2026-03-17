import re
from typing import List
from app.models.entity import Entity, EntityType

class EntityExtractor:
    """
    A unified interface for entity extraction.
    Currently uses robust heuristics and regex patterns.
    Designed to be swapped with an LLM-based extractor in the future.
    """

    def extract_entities(self, text: str) -> List[Entity]:
        entities = []
        
        # 1. User/Agent detection (Very basic heuristics for the prototype)
        # In a real chat log, we'd parse the speaker field, but here we scan content.
        if "user" in text.lower():
            entities.append(Entity(name="User", type=EntityType.PERSON))
        if "agent" in text.lower():
            entities.append(Entity(name="Agent", type=EntityType.PERSON))

        # 2. Heuristic: Topic detection (Capitalized words that aren't start of sentence? Too noisy.
        # Let's just look for specific keywords for the demo: "MEWS", "Memory", "Week")
        keywords = {
            "MEWS": EntityType.TOPIC,
            "Memory": EntityType.TOPIC,
            "AI": EntityType.TOPIC,
            "Python": EntityType.TOOL,
            "FastAPI": EntityType.TOOL
        }
        
        for word, etype in keywords.items():
            if word in text: # Case sensitive purely for this strict heuristic
                entities.append(Entity(name=word, type=etype))
        
        # Deduplicate by name
        unique_entities = {}
        for e in entities:
            if e.name not in unique_entities:
                unique_entities[e.name] = e
        
        return list(unique_entities.values())
