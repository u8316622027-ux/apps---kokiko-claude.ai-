FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APTEKA_BASE_URL=https://api.apteka.md \
    APTEKA_MEDIA_BASE_URL=https://api.apteka.md

WORKDIR /app

# Install runtime dependencies
RUN pip install --no-cache-dir \
    "pydantic>=2.7.0" \
    "pydantic-settings>=2.3.0"

# Copy application source
COPY app ./app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4)"

CMD ["python", "-m", "app.interfaces.mcp.server", "--host", "0.0.0.0", "--port", "8000"]
