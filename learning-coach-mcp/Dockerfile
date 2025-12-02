FROM python:3.11-slim

WORKDIR /app

# Install system deps (for pg_config etc if needed, though asyncpg is binary usually)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Default command
CMD ["uvicorn", "src.server:mcp", "--host", "0.0.0.0", "--port", "8080"]
