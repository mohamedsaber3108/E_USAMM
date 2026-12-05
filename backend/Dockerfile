FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

RUN pip install uv

COPY pyproject.toml uv.lock ./
RUN uv sync --no-dev

COPY . .

# Deployed commit, shown by /api/v1/health/ (pass with --build-arg GIT_SHA=<sha>; not a secret)
ARG GIT_SHA=unknown
ENV GIT_SHA=$GIT_SHA

# Fix line endings (Windows CRLF to Unix LF)
RUN apt-get update && apt-get install -y --no-install-recommends dos2unix && \
    dos2unix entrypoint.sh && \
    chmod +x entrypoint.sh && \
    apt-get remove -y dos2unix && \
    apt-get autoremove -y && \
    rm -rf /var/lib/apt/lists/*

RUN mkdir -p static staticfiles media

# Collect static using dev settings (no DB needed)
RUN DJANGO_SETTINGS_MODULE=config.settings.dev POSTGRES_DB="" \
    uv run python manage.py collectstatic --noinput 2>/dev/null || true

EXPOSE 8000

CMD ["./entrypoint.sh"]
