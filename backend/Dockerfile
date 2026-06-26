FROM python:3.12-slim

WORKDIR /app

RUN pip install uv

COPY pyproject.toml uv.lock ./
RUN uv sync --no-dev

COPY . .

RUN mkdir -p static staticfiles media

RUN uv run python manage.py collectstatic --noinput 2>/dev/null || true

EXPOSE 8000

RUN chmod +x entrypoint.sh && sed -i 's/\r$//' entrypoint.sh

CMD ["./entrypoint.sh"]
