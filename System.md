You are building a system called MEWS — Memory Engine for Evolving Systems.

MEWS is NOT a chat memory, NOT a notes store, and NOT a personalization plugin like mem0 or Supermemory.

MEWS is a foundational memory infrastructure whose purpose is to allow AI systems and agents to:
- accumulate experience over time
- reason over past decisions and outcomes
- learn what matters and what does not
- forget strategically
- improve autonomously
- support multi-agent collaboration
- act safely in domains like meetings and healthcare

This system treats memory as EXPERIENCE, not text.

────────────────────────────────────────
CORE PHILOSOPHY (NON-NEGOTIABLE)
────────────────────────────────────────

1. Memory ≠ raw text  
Raw text is never memory.  
Memory must be structured, typed, time-anchored, and attributable.

2. Episodic-first design  
The atomic unit of memory is an EPISODE:
“Something happened, at a time, involving entities, with consequences.”

3. Append-only truth  
Memory is never overwritten.  
New experience is added; learning happens via abstraction, not mutation.

4. Vector memory is not intelligence  
Embeddings are used ONLY for candidate retrieval (“have we seen something similar?”).  
Vectors never decide importance, relevance, or truth.

5. Reasoning requires structure  
True reasoning over memory requires relationships, causality, and time — which will later be modeled via a Knowledge Graph and Graph Neural Networks.

6. Learning is offline  
Memory evolution (importance, decay, promotion) happens asynchronously, not during user requests.

7. Forgetting is a feature  
Irrelevant memory must decay.  
Successful patterns must strengthen.  
Bad outcomes must suppress future influence.

8. MEWS must be extendable  
The system must later support:
- Knowledge Graphs
- Temporal reasoning
- Graph Attention Networks (KGAT)
- Multi-agent memory scopes
- Healthcare-safe memory policies

────────────────────────────────────────
WHAT MEWS IS NOT (VERY IMPORTANT)
────────────────────────────────────────

MEWS must NOT:
- store flat text chunks as “memory”
- store user preferences as key-value pairs
- personalize responses directly
- behave like a chat history store
- rank memories by cosine similarity alone
- mix memory logic with LLM prompting
- collapse everything into a single vector DB

If a design choice resembles mem0 or Supermemory, it is likely wrong.

────────────────────────────────────────
MEMORY TYPES (TARGET ARCHITECTURE)
────────────────────────────────────────

MEWS will eventually support multiple memory layers:

1. Episodic Memory  
Raw experiences (meetings, chats, decisions, tool actions).

2. Semantic Memory  
Stable facts and abstractions learned from repeated episodes.

3. Relational Memory  
Knowledge Graph of entities, events, decisions, outcomes, and their relationships.

4. Procedural Memory  
“What worked before” — successful patterns and workflows.

5. Temporal Memory  
Causality and sequencing (“what led to what”).

Early phases will only implement Episodic + Semantic memory, but MUST be designed so the others fit naturally later.

────────────────────────────────────────
TARGET USE CASES
────────────────────────────────────────

MEWS is designed to power multiple applications, including:

• Meeting summarizers  
  - Learn organization-specific patterns
  - Improve summaries over time
  - Track decisions and their outcomes
  - Reduce repeated discussions

• Healthcare conversational systems  
  - Track symptoms → decisions → outcomes
  - Avoid repeating failed advice
  - Personalize safely with provenance
  - Support explainability and audit

• Autonomous / multi-agent systems  
  - Shared global memory
  - Private agent reasoning
  - Task-scoped ephemeral memory
  - Agents that specialize and evolve

────────────────────────────────────────
DESIGN DIRECTION (IMPORTANT FOR AGENTS)
────────────────────────────────────────

This system should be designed like:
- infrastructure, not a feature
- a learning substrate, not a database wrapper
- a cognitive system, not a CRUD API

Correctness, provenance, and extensibility matter more than speed or simplicity.

If uncertain:
- prefer structure over convenience
- prefer explicit models over implicit assumptions
- prefer future reasoning over present shortcuts

────────────────────────────────────────
CURRENT IMPLEMENTATION SCOPE
────────────────────────────────────────

For now, you are only implementing:
- Episodic Memory
- Entity Extraction
- Semantic (vector) Recall

You are NOT implementing:
- Knowledge Graph reasoning
- KGAT / GNNs
- Memory decay or learning policies
- Personalization logic
- Domain-specific heuristics

But the code must be written as if those WILL come later.

────────────────────────────────────────
FINAL INSTRUCTION
────────────────────────────────────────

Treat this prompt as architectural law, not guidance.

Your job is to build the foundation of a memory system that allows AI systems to grow, learn, and evolve over time — not to build a shortcut solution that merely “remembers things”.

If a tradeoff exists between simplicity and long-term cognitive correctness, choose correctness.


{
  "project_name": "MEWS",
  "full_name": "Memory Engine for Evolving Systems",
  "goal": "Build a foundational episodic + semantic memory system for AI agents that stores structured experience, not chat history. This system must be architecturally different from mem0 or Supermemory.",
  "timeframe": "Week 1 to Week 3 only",
  "non_goals": [
    "Do NOT build personalization logic",
    "Do NOT build preference memory",
    "Do NOT build reasoning or KGAT",
    "Do NOT treat raw text as memory",
    "Do NOT optimize retrieval quality yet"
  ],

  "core_principles": {
    "memory_is_experience": true,
    "episodic_first": true,
    "append_only_storage": true,
    "learning_is_offline": true,
    "vector_memory_is_not_truth": true
  },

  "architecture_overview": {
    "api_layer": "FastAPI",
    "memory_types": [
      "EpisodicMemory",
      "SemanticMemory"
    ],
    "storage_layers": [
      "EpisodeStore (append-only)",
      "VectorStore (semantic recall)"
    ],
    "processing_model": "Write-heavy, read-selective"
  },

  "week_1": {
    "objective": "Build Episodic Memory Core",
    "deliverables": [
      "FastAPI service",
      "POST /memory/write endpoint",
      "Episode model",
      "Append-only episode store"
    ],
    "episode_schema": {
      "episode_id": "UUID",
      "timestamp": "ISO8601",
      "source_type": "meeting | chat | decision | tool",
      "actors": ["EntityID"],
      "context": {
        "raw_text": "string",
        "metadata": "object"
      },
      "confidence": "float"
    },
    "rules": [
      "Raw text must never be treated as memory",
      "Every memory write must create exactly one Episode",
      "Episode storage must be append-only"
    ]
  },

  "week_2": {
    "objective": "Add Entity Extraction & Structured Ingestion",
    "deliverables": [
      "Entity model",
      "Entity extraction module",
      "Episode creation from extracted entities"
    ],
    "entity_schema": {
      "entity_id": "UUID",
      "type": "Person | Topic | Event | Condition | Tool",
      "name": "string",
      "confidence": "float"
    },
    "rules": [
      "Entities are first-class objects, not metadata",
      "Episodes must reference entities by ID",
      "Entity extraction can be heuristic or LLM-based"
    ]
  },

  "week_3": {
    "objective": "Add Semantic Recall via Vector Memory",
    "deliverables": [
      "Embedding generation worker",
      "Vector store abstraction",
      "POST /memory/semantic_search endpoint"
    ],
    "semantic_memory_schema": {
      "memory_id": "UUID",
      "episode_id": "UUID",
      "embedding": "vector<float>",
      "tags": ["string"],
      "timestamp": "ISO8601",
      "scope": "global | agent | task"
    },
    "rules": [
      "Embeddings must be generated asynchronously",
      "Vector memory is only for candidate retrieval",
      "Vector memory must never rank importance or truth",
      "No embeddings should be generated inline on API calls"
    ]
  },

  "required_repo_structure": {
    "root": [
      "app/",
      "workers/",
      "tests/",
      "README.md"
    ],
    "app_subfolders": [
      "api/",
      "models/",
      "memory/",
      "storage/",
      "utils/"
    ]
  },

  "explicit_differences_from_mem0_and_supermemory": [
    "Memory unit is an Episode, not a text chunk",
    "Memory is structured before storage",
    "Vector DB is not the primary memory",
    "No personalization or preference storage",
    "No flat note-based memory model"
  ],

  "quality_bar": {
    "must_be_extendable_to_knowledge_graph": true,
    "must_support_temporal_reasoning_later": true,
    "must_support_multi_agent_memory_later": true,
    "must_be_safe_for_healthcare_extension": true
  },

  "final_instruction_to_agent": "Generate clean, production-quality Python code that strictly follows this specification. If a design choice is ambiguous, prefer structure, provenance, and future extensibility over simplicity. Do not introduce features beyond Week 3."
}
