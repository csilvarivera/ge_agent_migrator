import json
from unittest.mock import patch, MagicMock
import pytest
from app import app

@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

@patch('app.get_google_auth_token')
@patch('app.requests.get')
def test_list_agents_endpoint(mock_get, mock_token, client):
    # Mock auth token
    mock_token.return_value = "fake-access-token"

    # Mock Discovery Engine API response
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "agents": [
            {
                "name": "projects/test-project/locations/global/collections/default_collection/engines/test-app/assistants/default_assistant/agents/user-agent-1",
                "displayName": "Low Code User Agent",
                "description": "A low code test agent",
                "lowCodeAgentDefinition": {
                    "prompt": "Say hello world."
                }
            },
            {
                "name": "projects/test-project/locations/global/collections/default_collection/engines/test-app/assistants/default_assistant/agents/adk-agent-1",
                "displayName": "ADK Reasoning Agent",
                "description": "ADK backend agent",
                "reasoningEngineId": "projects/test-project/locations/us-central1/reasoningEngines/12345"
            }
        ]
    }
    mock_get.return_value = mock_response

    # Call API
    response = client.post('/api/list-agents', json={
        "source_project": "test-project",
        "source_location": "global",
        "source_app_id": "test-app"
    })

    assert response.status_code == 200
    data = json.loads(response.data)
    assert "agents" in data
    
    agents = data["agents"]
    assert len(agents) == 2
    
    # Validate user agent
    user_agent = next(a for a in agents if a["id"] == "user-agent-1")
    assert user_agent["displayName"] == "Low Code User Agent"
    assert user_agent["isUserAgent"] is True
    assert user_agent["type"] == "User Agent (Low-Code)"
    
    # Validate ADK agent
    adk_agent = next(a for a in agents if a["id"] == "adk-agent-1")
    assert adk_agent["isUserAgent"] is False
    assert adk_agent["type"] == "ADK Agent (Reasoning Engine)"

@patch('app.get_google_auth_token')
@patch('app.requests.post')
def test_migrate_agents_endpoint(mock_post, mock_token, client):
    # Mock token
    mock_token.return_value = "fake-access-token"

    # Mock post response (Creation success)
    mock_response = MagicMock()
    mock_response.status_code = 201
    mock_post.return_value = mock_response

    payload = {
        "target_project": "target-project",
        "target_location": "global",
        "target_app_id": "target-app",
        "agents": [
            {
                "displayName": "User Agent",
                "rawDefinition": {
                    "displayName": "User Agent",
                    "description": "Low Code description",
                    "lowCodeAgentDefinition": {
                        "prompt": "Execute migration test"
                    }
                }
            }
        ]
    }

    response = client.post('/api/migrate-agents', json=payload)
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data["successCount"] == 1
    assert data["failedCount"] == 0
