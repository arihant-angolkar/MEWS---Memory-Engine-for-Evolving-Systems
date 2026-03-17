from fastapi.testclient import TestClient
from app.main import app
import os
import shutil

client = TestClient(app)

def setup_module(module):
    # Clean up data dir before tests if possible
    if os.path.exists("data"):
        try:
            shutil.rmtree("data")
        except OSError:
            # On Windows, this fails if files are open (e.g. by the running server).
            # We will proceed without cleaning, assuming tests can handle existing data or we just append.
            pass

def test_health():
    response = client.get("/health")
    assert response.status_code == 200

def test_ingest_memory():
    # Test the full pipeline: Input Text -> Extract -> Store Entity -> Store Episode
    payload = {
        "text": "User discussed Python and MEWS with the Agent",
        "source_type": "chat",
        "metadata": {"session": "test-1"}
    }
    
    response = client.post("/memory/ingest", json=payload)
    if response.status_code != 200:
        print(response.json())
        
    assert response.status_code == 200
    data = response.json()
    
    # 1. Check Episode Structure
    assert "episode_id" in data
    assert data["context"]["raw_text"] == payload["text"]
    assert len(data["actors"]) > 0 # Should have found User, Agent, MEWS, Python
    
    # 2. Verify Entities were stored
    assert os.path.exists("data/entities.jsonl")
    with open("data/entities.jsonl", "r") as f:
        content = f.read()
        assert "User" in content
        assert "Agent" in content
        assert "MEWS" in content
        assert "Python" in content

    # 3. Verify Episode was stored
    assert os.path.exists("data/episodes.jsonl")
    with open("data/episodes.jsonl", "r") as f:
        content = f.read()
        assert payload["text"] in content
        # Ensure actors are linked (UUIDs should be present)
        for actor_id in data["actors"]:
            assert actor_id in content
