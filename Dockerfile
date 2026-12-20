FROM python:3.12-slim

LABEL io.modelcontextprotocol.server.name="io.github.oxxring/elastomer-compatibility-and-cset-mcp" \
      org.opencontainers.image.source="https://github.com/oxxring/elastomer-compatibility-and-cset-mcp" \
      org.opencontainers.image.description="Zero-dependency O-ring elastomer screening MCP server (584 compounds, 7,736 chemical pairings)" \
      org.opencontainers.image.licenses="MIT"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY data/ ./data/
COPY scripts/ ./scripts/
COPY server.json glama.json LICENSE README.md ./

RUN useradd --create-home --uid 10001 mcpuser && chown -R mcpuser:mcpuser /app
USER mcpuser

ENTRYPOINT ["python", "-B", "/app/scripts/mcp_server.py"]
