# Gemini Enterprise - Agent Migrator

A web app to migrate user-created low-code agents between Gemini Enterprise applications.

> [!IMPORTANT]  
> **Disclaimer**: This is not an official Google product. It is licensed under the Apache License 2.0. See [LICENSE](file:///Users/csilvarivera/Documents/ge_agent_migrator/LICENSE) for details.

> [!WARNING]  
> **Datastore & Tool Warning**: This utility performs a direct low-code configuration structure copy during migration. It **does not** verify whether the target datastores or tool definitions referenced within `lowCodeAgentDefinition` exist or are accessible in the target project environment. You must ensure these assets are manually created or linked in the target Gemini Enterprise app environment post-migration.

---

## 🚀 Quick Start (Local Development)

1. **Requirements**:
   * Python >= 3.13
   * [uv](https://github.com/astral-sh/uv) package manager

2. **Configure Environment Variables**:
   Copy the example environment file and fill in your Google Cloud and Gemini Enterprise app configuration details:
   ```bash
   cp .env-example .env
   ```
   *For a detailed explanation of the variables, see the [Environment Configuration](#-environment-configuration) section below.*

3. **Create Environment & Restore**:
   ```bash
   uv venv --python 3.13
   source .venv/bin/activate
   uv pip install -e .
   ```

4. **Run Server**:
   ```bash
   python app.py
   ```
   Open your browser at [http://127.0.0.1:5001](http://127.0.0.1:5001)

5. **Run Test Suite**:
   ```bash
   .venv/bin/pytest test_app.py
   ```

---

## ☁️ Google Cloud Run Deployment

Deploying to Cloud Run takes only two commands using Google Artifact Registry and Cloud Build:

### Step 1: Build the Image
Submit the build to Google Cloud Build to compile the Docker container and store it in your artifact registry:
```bash
gcloud builds submit --tag gcr.io/YOUR_PROJECT_ID/ge-agent-migrator
```

### Step 2: Deploy to Cloud Run
Run the container in Cloud Run with standard access permissions:
```bash
gcloud run deploy ge-agent-migrator \
    --image gcr.io/YOUR_PROJECT_ID/ge-agent-migrator \
    --platform managed \
    --region us-central1 \
    --allow-unauthenticated \
    --set-env-vars GOOGLE_CLOUD_PROJECT=YOUR_PROJECT_ID
```

*Note: Ensure that the Cloud Run service account has the **Discovery Engine Editor** IAM permissions to be able to read and write agents.*

---

## ⚙️ Environment Configuration

The application uses a `.env` file in the root directory to load default values into the migration panel. You can reference [`.env-example`](file:///Users/csilvarivera/Documents/ge_agent_migrator/.env-example) to configure these values:

| Variable Name | Description | Example / Default |
|---|---|---|
| `GOOGLE_CLOUD_PROJECT` | Default Google Cloud Project ID for the **Source** environment | `my-source-project-123` |
| `GOOGLE_CLOUD_LOCATION` | Default API region location for the **Source** environment (`global`, `us`, or `eu`) | `global` |
| `ORIGIN_GE_APP_ID` | Default Gemini Enterprise Application ID for the **Source** environment | `origin-app-id` |
| `TARGET_GOOGLE_CLOUD_PROJECT` | Default Google Cloud Project ID for the **Target** environment | `my-target-project-456` |
| `TARGET_GOOGLE_CLOUD_LOCATION` | Default API region location for the **Target** environment (`global`, `us`, or `eu`) | `global` |
| `TARGET_GE_APP_ID` | Default Gemini Enterprise Application ID for the **Target** environment | `target-app-id` |

