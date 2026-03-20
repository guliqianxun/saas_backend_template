FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
	PYTHONUNBUFFERED=1

# Install uv via pip
RUN pip install --no-cache-dir uv

# Copy dependency files first for better cache
COPY pyproject.toml uv.lock* README.md ./

# Install dependencies (production only)
RUN uv sync --frozen --no-cache --no-dev

# Copy application code
COPY app/ ./app/
COPY static/ ./static/

# Create data directories
RUN mkdir -p datas/uploads datas/outputs

# Run as non-root for safer cloud deployments
RUN groupadd --system app && useradd --system --gid app --create-home app \
	&& chown -R app:app /app
USER app

EXPOSE 8000

CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
