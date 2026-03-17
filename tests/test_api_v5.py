from fastapi.testclient import TestClient
from unittest.mock import MagicMock
import sys
import pytest
import shutil
import os

# 1. Setup Mock BEFORE importing app
mock_driver = MagicMock()
mock_session = MagicMock()
mock_result = MagicMock()
mock_driver.session.return_value.__enter__.return_value = mock_session
mock_session.run.return_value = mock_result
# Configure iterator for result
mock_result.__iter__.return_value = [] 
# Configure single() for get_last_node
mock_record = MagicMock()
mock_record.__getitem__.side_effect = lambda x: "mock_id" if x == "id" else "mock_val"
mock_result.single.return_value = None # Default empty

sys.modules["neo4j"] = MagicMock()
sys.modules["neo4j"].GraphDatabase.driver.return_value = mock_driver

from app.main import app

client = TestClient(app)

def setup_module(module):
    if os.path.exists("data"):
        try:
            shutil.rmtree("data")
        except OSError:
            pass

def test_temporal_logic():
    # Ingest
    res1 = client.post("/memory/ingest", json={"text": "Event 1", "source_type": "meeting"})
    if res1.status_code != 200:
        with open("failure.txt", "w") as f: f.write(f"Ingest 1: {res1.text}")
    assert res1.status_code == 200
    
    # Configure mock to return a "previous node" for the next call
    mock_result.single.return_value = {"n": {"id": "prev_id"}}
    
    # Ingest 2
    res2 = client.post("/memory/ingest", json={"text": "Event 2", "source_type": "meeting"})
    if res2.status_code != 200:
        with open("failure.txt", "w") as f: f.write(f"Ingest 2: {res2.text}")
    assert res2.status_code == 200

    # Timeline
    mock_result.__iter__.return_value = [{"e": {"id": "e1"}}, {"e": {"id": "e2"}}]
    
    res3 = client.get("/memory/timeline")
    if res3.status_code != 200:
        with open("failure.txt", "w") as f: f.write(f"Timeline: {res3.text}")
    assert res3.status_code == 200
    assert len(res3.json()) == 2

def test_causality_explanation():
    # Explanation
    mock_result.__iter__.return_value = [{
        "o": {"id": "outcome1"},
        "d": {"id": "decision1"},
        "e": {"id": "event1"}
    }]
    
    res = client.get("/memory/explain/outcome1")
    if res.status_code != 200:
        with open("failure.txt", "w") as f: f.write(f"Explain: {res.text}")
    assert res.status_code == 200
    data = res.json()
    assert len(data) == 1
    assert data[0]["outcome"]["id"] == "outcome1"
