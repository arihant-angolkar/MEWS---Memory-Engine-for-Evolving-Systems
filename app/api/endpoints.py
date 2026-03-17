from fastapi import APIRouter, HTTPException, Depends
from typing import List
from uuid import UUID

from app.models.episode import Episode
from app.storage.episode_store import EpisodeStore

router = APIRouter()

# Dependency for EpisodeStore
# In a real app we might use a proper DI container or singleton pattern more formally.
def get_store():
    return EpisodeStore()

@router.post("/memory/write", response_model=dict)
async def write_memory(episode: Episode, store: EpisodeStore = Depends(get_store)):
    """
    Writes a new episodic memory to the append-only store.
    Strictly accepts a full Episode object (the client is responsible for structure for now).
    """
    try:
        store.add_episode(episode)
        return {"status": "success", "episode_id": str(episode.episode_id)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/debug/episodes", response_model=List[Episode])
async def list_episodes(limit: int = 50, store: EpisodeStore = Depends(get_store)):
    """
    Debug endpoint to view recent episodes.
    """
    return store.list_episodes(limit=limit)

@router.get("/debug/episode/{episode_id}", response_model=Episode)
async def get_episode(episode_id: UUID, store: EpisodeStore = Depends(get_store)):
    """
    Debug endpoint to retrieve a specific episode by ID.
    """
    episode = store.get_episode(episode_id)
    if not episode:
        raise HTTPException(status_code=404, detail="Episode not found")
    return episode
