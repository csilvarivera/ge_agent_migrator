import os
import logging
import requests
from flask import Flask, render_template, jsonify, request
from dotenv import load_dotenv
import google.auth
import google.auth.transport.requests

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

load_dotenv()

app = Flask(__name__)

def get_google_auth_token(user_project):
    """Obtains a Google access token for authenticating REST API calls."""
    try:
        credentials, project = google.auth.default(
            scopes=["https://www.googleapis.com/auth/cloud-platform"]
        )
        auth_req = google.auth.transport.requests.Request()
        credentials.refresh(auth_req)
        return credentials.token
    except Exception as e:
        logger.error(f"Failed to acquire Google Auth Token: {e}")
        raise

@app.route('/')
def index():
    # Read defaults from .env
    config = {
        "SOURCE_PROJECT": os.getenv("GOOGLE_CLOUD_PROJECT", ""),
        "SOURCE_LOCATION": os.getenv("GOOGLE_CLOUD_LOCATION", "global"),
        "SOURCE_APP_ID": os.getenv("ORIGIN_GE_APP_ID", ""),
        "TARGET_PROJECT": os.getenv("TARGET_GOOGLE_CLOUD_PROJECT", ""),
        "TARGET_LOCATION": os.getenv("TARGET_GOOGLE_CLOUD_LOCATION", "global"),
        "TARGET_APP_ID": os.getenv("TARGET_GE_APP_ID", "")
    }
    return render_template('index.html', config=config)

@app.route('/api/list-agents', methods=['POST'])
def list_agents():
    data = request.json or {}
    source_project = data.get("source_project")
    source_location = data.get("source_location", "global")
    source_app_id = data.get("source_app_id")

    if not source_project or not source_app_id:
        return jsonify({"error": "Source Project and App ID are required"}), 400

    try:
        token = get_google_auth_token(source_project)
    except Exception as e:
        return jsonify({"error": f"Authentication failed: {str(e)}"}), 500

    # Discovery Engine API endpoint for agents list
    # https://discoveryengine.googleapis.com/v1alpha/projects/{PROJECT}/locations/{LOC}/collections/default_collection/engines/{APP_ID}/assistants/default_assistant/agents
    url = f"https://discoveryengine.googleapis.com/v1alpha/projects/{source_project}/locations/{source_location}/collections/default_collection/engines/{source_app_id}/assistants/default_assistant/agents"
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "X-Goog-User-Project": source_project
    }

    logger.info(f"Listing agents from: {url}")
    try:
        response = requests.get(url, headers=headers)
        if response.status_code != 200:
            logger.error(f"Google API listing error ({response.status_code}): {response.text}")
            return jsonify({"error": f"Google API error: {response.text}"}), response.status_code
        
        res_data = response.json()
        agents = res_data.get("agents", [])
        
        processed_agents = []
        for agent in agents:
            # Determine agent type and check if user agent
            is_user_agent = "lowCodeAgentDefinition" in agent
            
            # Extract key details
            name_parts = agent.get("name", "").split("/")
            agent_id = name_parts[-1] if name_parts else ""
            display_name = agent.get("displayName", "Unnamed Agent")
            description = agent.get("description", "No description available.")
            
            # Determine type label and scope
            if is_user_agent:
                agent_type = "User Agent (Low-Code)"
                permission_scope = "Collection Default"
            elif "reasoningEngineId" in str(agent):
                agent_type = "ADK Agent (Reasoning Engine)"
                permission_scope = "ADK Runtime"
            else:
                agent_type = "System Agent"
                permission_scope = "System"

            processed_agents.append({
                "id": agent_id,
                "displayName": display_name,
                "description": description,
                "type": agent_type,
                "permissionScope": permission_scope,
                "isUserAgent": is_user_agent,
                "rawDefinition": agent
            })

        return jsonify({"agents": processed_agents})

    except Exception as e:
        logger.exception("Error fetching agents list")
        return jsonify({"error": f"Server error: {str(e)}"}), 500

@app.route('/api/migrate-agents', methods=['POST'])
def migrate_agents():
    data = request.json or {}
    
    target_project = data.get("target_project")
    target_location = data.get("target_location", "global")
    target_app_id = data.get("target_app_id")
    agents_to_migrate = data.get("agents", [])

    if not target_project or not target_app_id:
        return jsonify({"error": "Target Project and App ID are required"}), 400
    if not agents_to_migrate:
        return jsonify({"error": "No agents selected for migration"}), 400

    try:
        token = get_google_auth_token(target_project)
    except Exception as e:
        return jsonify({"error": f"Authentication failed: {str(e)}"}), 500

    url = f"https://discoveryengine.googleapis.com/v1alpha/projects/{target_project}/locations/{target_location}/collections/default_collection/engines/{target_app_id}/assistants/default_assistant/agents"
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "X-Goog-User-Project": target_project
    }

    success_count = 0
    failed_agents = []

    for agent_data in agents_to_migrate:
        # Prepare payload - strips read-only system fields like 'name' and output fields
        raw_agent = agent_data.get("rawDefinition", {})
        
        # Reconstruct the payload nicely
        # TODO: Add automatic datastore / tools mapping verification.
        # WARNING: This migration endpoint copies the low-code agent structure directly, 
        # but does NOT verify if any datastores or tools referenced in lowCodeAgentDefinition 
        # exist or are accessible in the target project environment. If they don't, you must 
        # manually recreate or link them in the Target Gemini Enterprise app after migration.
        migration_payload = {
            "displayName": raw_agent.get("displayName"),
            "description": raw_agent.get("description", ""),
            "lowCodeAgentDefinition": raw_agent.get("lowCodeAgentDefinition", {})
        }
        
        # Include prompt and other fields if present
        if "prompt" in raw_agent:
            migration_payload["prompt"] = raw_agent["prompt"]

        logger.info(f"Migrating agent '{migration_payload['displayName']}' to: {url}")
        
        try:
            response = requests.post(url, headers=headers, json=migration_payload)
            logger.info(f"Discovery Engine response for '{migration_payload['displayName']}': Code {response.status_code}, Content: {response.text}")
            if response.status_code in [200, 201]:
                success_count += 1
            else:
                logger.error(f"Failed migrating {migration_payload['displayName']}: ({response.status_code}) {response.text}")
                failed_agents.append({
                    "displayName": migration_payload["displayName"],
                    "error": response.text
                })
        except Exception as ex:
            logger.exception(f"Error migrating {migration_payload['displayName']}")
            failed_agents.append({
                "displayName": migration_payload["displayName"],
                "error": str(ex)
            })

    return jsonify({
        "successCount": success_count,
        "failedCount": len(failed_agents),
        "failedAgents": failed_agents
    })

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5001))
    is_cloud_run = "PORT" in os.environ
    app.run(host='0.0.0.0', port=port, debug=not is_cloud_run)
