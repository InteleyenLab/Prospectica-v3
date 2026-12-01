FROM python:3.11-slim

RUN apt-get update \
  && apt-get install -y --no-install-recommends curl nodejs npm git nginx gettext-base \
  && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.9.26 /uv /uvx /bin/

WORKDIR /app

COPY package.json package-lock.json ./
COPY frontend/package.json frontend/package-lock.json ./frontend/
COPY backend/pyproject.toml backend/uv.lock ./backend/

RUN npm ci \
  && npm ci --prefix frontend \
  && cd backend && uv sync --frozen && uv pip install gunicorn

COPY . .

RUN npm --prefix frontend run build

ARG GIT_COMMIT=unknown
ENV GIT_COMMIT=${GIT_COMMIT}
ENV FLASK_DEBUG=False

RUN chmod +x /app/docker/entrypoint.sh \
  && useradd -m -u 1000 appuser \
  && chown -R appuser:appuser /app
USER appuser

EXPOSE 3000 5001

HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
  CMD curl -f http://localhost:3000/ && curl -f http://localhost:3000/health || exit 1

CMD ["/app/docker/entrypoint.sh"]
