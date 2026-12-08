# Root Dockerfile for Glama's build check (it looks for a Dockerfile in the repository root).
# Runs mcp-server/server.py. Not built on the box (Docker is not installed).
FROM python:3.12-slim
WORKDIR /app
COPY mcp-server/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY mcp-server/server.py .
COPY mcp-server/vendor/ ./vendor/
ENTRYPOINT ["python", "server.py"]
