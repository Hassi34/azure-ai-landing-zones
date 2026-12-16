# Agent portal backend image (portal ADR-0115, ADR-0118). Built once per pipeline run, pushed to the
# environment's registry and run on Container Apps with a user-assigned managed identity.
# Base image: the official Python 3.13 slim image; refresh the tag (and rebuild) for security fixes.
FROM python:3.13-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Every transitive dependency is pinned and hash-checked (requirements.txt is compiled from requirements.in).
COPY requirements.txt .
RUN pip install --require-hashes --no-deps -r requirements.txt

COPY portal_api ./portal_api

RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin portal
USER 10001

EXPOSE 8000

# Container Apps terminates TLS in front of the container and forwards X-Forwarded-* headers.
CMD ["uvicorn", "portal_api.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*", "--no-server-header"]
