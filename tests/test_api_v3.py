from fastapi.testclient import TestClient
from app.main import app
import time
import os
import shutil

client = TestClient(app)

def setup_module(module):
    if os.path.exists("data"):
        try:
            shutil.rmtree("data")
        except:
            pass

def test_semantic_search_flow():
    # 1. Ingest a memory
    text = "The user is planning to build a graph neural network for recommendation."
    response = client.post("/memory/ingest", json={
        "text": text,
        "source_type": "chat"
    })
    assert response.status_code == 200
    episode_id = response.json()["episode_id"]
    
    # 2. Wait for async background task to complete
    # In a real test env with TestClient, BackgroundTasks are executed synchronously (usually), 
    # but let's be safe or just assume TestClient behavior. 
    # Starlette TestClient runs background tasks AFTER the response is sent.
    # So we don't strictly need to sleep if it's synchronous in test, but let's check.
    
    # 3. Search for it
    query = "graph neural network" # Should match
    
    # With TestClient, background tasks might need explicit handling or just run. 
    # Let's try searching immediately.
    
    response = client.post(f"/memory/search?query={query}&k=1")
    assert response.status_code == 200
    results = response.json()
    
    # Verify we found results
    assert len(results) > 0
    top_result = results[0]
    
    # Verify it's the right episode
    assert top_result["episode"]["episode_id"] == episode_id
    assert "graph neural network" in top_result["episode"]["context"]["raw_text"]
    
    # Verify score exists
    assert "score" in top_result
    print(f"Match score: {top_result['score']}")
