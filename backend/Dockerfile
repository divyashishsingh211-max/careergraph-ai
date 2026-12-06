# CareerGraph AI backend image.
#
# Build from the backend/ directory:
#   docker build -t careergraph-backend .
#
# This image does not contain secrets. Supply them at run time. Run Alembic
# migrations as a separate release step before starting a new image:
#   docker run --rm --env-file backend.env careergraph-backend alembic upgrade head

FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install dependencies first so source-only changes reuse this layer.
COPY requirements.txt ./
RUN python -m pip install --upgrade pip \
    && python -m pip install -r requirements.txt \
    && python -m pip check

COPY alembic.ini ./
COPY alembic ./alembic
COPY app ./app

# Run as an unprivileged user and keep uploaded resumes in a dedicated,
# writable directory that can be mounted as a persistent volume.
RUN groupadd --system careergraph \
    && useradd --system --gid careergraph --create-home careergraph \
    && mkdir -p /app/uploads \
    && chown -R careergraph:careergraph /app

USER careergraph

EXPOSE 8000

# The application refuses unsafe production settings at startup (weak secret,
# DEBUG=True, SQLite, wildcard or plain-HTTP CORS origins).
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers"]
