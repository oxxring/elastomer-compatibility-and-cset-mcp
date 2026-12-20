FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY data/ ./data/
COPY scripts/ ./scripts/
COPY server.json glama.json LICENSE README.md ./

RUN useradd --create-home --uid 10001 mcpuser && chown -R mcpuser:mcpuser /app
USER mcpuser

ENTRYPOINT ["python", "-B", "/app/scripts/mcp_server.py"]
