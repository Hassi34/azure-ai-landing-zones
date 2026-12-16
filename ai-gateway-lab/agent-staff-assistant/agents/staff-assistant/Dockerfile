# syntax=docker/dockerfile:1
# Staff assistant image: the API (default command) and the in-VNet smoke job (`python -m smoke`) in one image, so the
# digest the smoke test proves is the digest that serves (ADR-044).
#
# Build from this agent's folder (agents/staff-assistant: the context holds the package, its data and the smoke
# package; .dockerignore here allow-lists them):
#   docker build --platform linux/amd64 -t staff-assistant:local agents/staff-assistant
#
#checkov:skip=CKV_DOCKER_2:Container Apps ignores HEALTHCHECK; the probes live in infra/app.tf, and the same image runs the smoke job, which serves nothing.

# Both stages use Python 3.12 slim (Debian trixie) pinned by digest (multi-arch index of 2026-11-28), written out in
# each FROM so scanners and update bots can read it. Bump the tag and the digest together, in both lines.

# ------------------------------------------------------------------------------------------------ build: dependencies
FROM python:3.12.16-slim-trixie@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS build

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_ROOT_USER_ACTION=ignore

RUN python -m venv /opt/venv
COPY requirements.txt /tmp/requirements.txt
# Every distribution is pinned by hash and installed from a wheel: nothing is compiled, so no compiler is needed here
# and none can reach the final image.
RUN /opt/venv/bin/pip install --require-hashes --only-binary=:all: --no-deps -r /tmp/requirements.txt \
 && /opt/venv/bin/python -m compileall -q /opt/venv

# ------------------------------------------------------------------------------------------------ runtime
FROM python:3.12.16-slim-trixie@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS runtime

LABEL org.opencontainers.image.title="staff-assistant" \
      org.opencontainers.image.description="Hospital staff admin-policy assistant (synthetic data) behind the private AI gateway" \
      org.opencontainers.image.source="https://dev.azure.com/contoso-healthcare/agent-sta/_git/agent-staff-assistant"

ENV PATH="/opt/venv/bin:${PATH}" \
    PYTHONPATH=/srv \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# A numeric, non-root user without a home or shell (Microsoft's agent-landing-zone samples use uid 10001 too).
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin app

COPY --from=build /opt/venv /opt/venv
COPY staff_assistant /srv/staff_assistant
COPY data /srv/data
COPY smoke /srv/smoke
# Files stay owned by root and read-only for the app user; bytecode is compiled now because it cannot be written later.
RUN python -m compileall -q /srv

WORKDIR /srv
USER 10001
EXPOSE 8080
CMD ["python", "-m", "staff_assistant"]
