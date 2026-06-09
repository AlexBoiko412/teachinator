FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source
COPY . .

# Create data directory for SQLite
RUN mkdir -p /app/data

# Run tests during build — set SKIP_TESTS=1 to bypass (dev only)
ARG SKIP_TESTS=0
RUN if [ "$SKIP_TESTS" = "0" ]; then \
      GROQ_API_KEY=build-test LLM_PROVIDER=groq \
      pytest tests/ -q --tb=short; \
    else \
      echo "⚠️  Tests skipped (SKIP_TESTS=1)"; \
    fi

# Run Alembic migrations then start server
CMD ["sh", "-c", "alembic upgrade head && uvicorn main:app --host 0.0.0.0 --port 8000"]
