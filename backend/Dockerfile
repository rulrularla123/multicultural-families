FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
COPY pyproject.toml ./
COPY app ./app
COPY ingest ./ingest
COPY scripts ./scripts
COPY data ./data
RUN pip install -e .
COPY alembic.ini ./
COPY alembic ./alembic
RUN adduser --disabled-password --gecos "" appuser && chown -R appuser:appuser /app
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=30s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)" || exit 1
CMD ["sh", "-c", "alembic upgrade head && python -m ingest load && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
