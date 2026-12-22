# syntax=docker/dockerfile:1.7
FROM node:22-bookworm-slim AS frontend
RUN npm install --global pnpm@9.15.9
WORKDIR /build/web
COPY web/package.json web/pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
COPY web/ ./
ARG VITE_BASE_PATH=/
RUN VITE_BASE_PATH=${VITE_BASE_PATH} pnpm build

FROM ghcr.io/astral-sh/uv:0.11.19 AS uv-bin
FROM python:3.12-slim-bookworm AS backend
ARG TARGETARCH
COPY --from=uv-bin /uv /usr/local/bin/uv
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates && rm -rf /var/lib/apt/lists/*
ARG LONGBRIDGE_VERSION=v0.28.7
RUN case "$TARGETARCH" in \
      arm64) checksum=e67468d6abf34b5b0c4b82921b2ac0ebf43d459f27c179320d217f725aec46b0 ;; \
      amd64) checksum=2e2a8bb2add75c77248d0311c83e02f5d5a06cbeacd7162887d25b7d96fc1e97 ;; \
      *) exit 1 ;; \
    esac && \
    curl --fail --location --retry 3 "https://assets.lbkrs.com/github/release/longbridge-terminal/${LONGBRIDGE_VERSION}/longbridge-terminal-linux-musl-${TARGETARCH}.tar.gz" -o /tmp/longbridge.tgz && \
    echo "$checksum  /tmp/longbridge.tgz" | sha256sum -c - && \
    tar -xzf /tmp/longbridge.tgz -C /usr/local/bin longbridge && rm -f /tmp/longbridge.tgz
WORKDIR /app
ENV UV_PROJECT_ENVIRONMENT=/opt/venv UV_LINK_MODE=copy
COPY pyproject.toml uv.lock ./
COPY src/ ./src/
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev --no-editable

FROM python:3.12-slim-bookworm AS runtime
ARG VITE_BASE_PATH=/
ARG APP_VERSION=0.1.0
LABEL org.opencontainers.image.title="Zhangzui" org.opencontainers.image.version="${APP_VERSION}"
RUN apt-get update && apt-get install -y --no-install-recommends nginx supervisor ca-certificates \
    && rm -rf /var/lib/apt/lists/* /etc/nginx/sites-enabled/default /etc/nginx/conf.d/default.conf \
    && groupadd --gid 10001 app && useradd --uid 10001 --gid app --create-home app
WORKDIR /app
ENV PATH="/opt/venv/bin:${PATH}" PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    API_HOST=127.0.0.1 API_PORT=8000 DATA_DIR=/app/data UPLOAD_DIR=/app/uploads \
    AUTO_MIGRATE=1 CREWAI_STORAGE_DIR=/app/data/crewai TZ=Asia/Shanghai \
    CREWAI_TELEMETRY_DISABLED=true OTEL_SDK_DISABLED=true CREWAI_TRACING_ENABLED=false
COPY --from=backend /opt/venv /opt/venv
COPY --from=backend /usr/local/bin/longbridge /usr/local/bin/longbridge
COPY alembic.ini ./
COPY alembic/ ./alembic/
COPY skills/ ./skills/
COPY licenses/ ./licenses/
COPY --from=frontend /build/web/dist /usr/share/nginx/html
COPY docker/nginx.conf /etc/nginx/nginx.conf
COPY docker/nginx.conf.template docker/render_nginx.py /tmp/nginx-build/
RUN python /tmp/nginx-build/render_nginx.py "${VITE_BASE_PATH}" /tmp/nginx-build/nginx.conf.template /etc/nginx/conf.d/app.conf \
    && rm -rf /tmp/nginx-build \
    && mkdir -p /app/data /app/uploads /home/app/.longbridge \
    && chown -R app:app /app /home/app
COPY docker/supervisord.conf /etc/supervisor/app.conf
COPY --chmod=755 docker/entrypoint.sh /usr/local/bin/app-entrypoint
USER app
EXPOSE 8080
VOLUME ["/app/data", "/app/uploads", "/home/app/.longbridge"]
HEALTHCHECK --interval=15s --timeout=5s --start-period=60s --retries=3 CMD ["zhangzui", "healthcheck"]
ENTRYPOINT ["app-entrypoint"]
CMD ["/usr/bin/supervisord", "-c", "/etc/supervisor/app.conf"]
