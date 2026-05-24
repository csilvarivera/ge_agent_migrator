# Use standard, official python lightweight base image
FROM python:3.13-slim

# Install uv for rapid and reliable dependency restoration
COPY --from=ghcr.io/astral-sh/uv:0.8.4 /uv /uvx /bin/

# Set the working directory
WORKDIR /app

# Copy configuration and dependency files first for layer caching
COPY pyproject.toml ./

# Restore dependencies using the PyPI index (configured in pyproject.toml)
RUN uv pip install --system --require-hashes=false -r pyproject.toml

# Copy application code and resources
COPY app.py ./
COPY templates/ ./templates/

# Cloud Run uses the PORT env variable (defaults to 8080)
ENV PORT=8080

# Launch using production-ready Gunicorn web server
CMD exec gunicorn --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 60 app:app
