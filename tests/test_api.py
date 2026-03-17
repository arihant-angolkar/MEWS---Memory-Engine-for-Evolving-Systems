import pytest
import os
import shutil
from fastapi.testclient import TestClient
from app.main import app
from app.storage.episode_store import EpisodeStore

# Setup TestClient
client = TestClient(app)

# Use a separate data directory for tests to avoid messing up real data
TEST_DATA_DIR = "test_data"

@pytest.fixture(scope="module", autouse=True)
def cleanup_test_data():
    # Setup
    if os.path.exists(TEST_DATA_DIR):
        shutil.rmtree(TEST_DATA_DIR)
    
    # Override the dependency to use the test data directory
    # We need to override the 'get_store' dependency in the app
    from app.api.endpoints import get_store
    
    def get_test_store():
        return EpisodeStore(data_dir=TEST_DATA_DIR)
        
    app.dependency_overrides[get_store] = get_test_store
    
    yield
    
    # Teardown
    if os.path.exists(TEST_DATA_DIR):
        shutil.rmtree(TEST_DATA_DIR)

def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["system"] == "MEWS"

def test_write_memory_valid():
    payload = {
        "source_type": "chat",
        "actors": ["user_1"],
        "context": {
            "raw_text": "Hello, this is a test memory.",
            "metadata": {"session": "123"}
        },
        "confidence": 0.95
    }
    response = client.post("/memory/write", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert "episode_id" in data

def test_write_memory_invalid():
    # Missing source_type and context
    payload = {
        "actors": ["user_1"]
    }
    response = client.post("/memory/write", json=payload)
    assert response.status_code == 422

def test_read_memory_debug():
    # First write a memory
    payload = {
        "source_type": "decision",
        "actors": ["agent_alpha"],
        "context": {
            "raw_text": "Decided to run test.",
            "metadata": {}
        }
    }
    write_res = client.post("/memory/write", json=payload)
    assert write_res.status_code == 200
    
    # Now read it back via list
    list_res = client.get("/debug/episodes")
    assert list_res.status_code == 200
    episodes = list_res.json()
    assert len(episodes) > 0
    
    # Find our episode
    found = False
    for ep in episodes:
        if ep["context"]["raw_text"] == "Decided to run test.":
            found = True
            break
    assert found

    # Read specific episode
    ep_id = write_res.json()["episode_id"]
    get_res = client.get(f"/debug/episode/{ep_id}")
    assert get_res.status_code == 200
    assert get_res.json()["episode_id"] == ep_id
