FROM node:22-slim AS web
WORKDIR /web
RUN corepack enable
COPY web/package.json web/pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
COPY web/ ./
RUN pnpm build

FROM python:3.13-slim
WORKDIR /srv
ENV FASTEMBED_CACHE_PATH=/srv/models PYTHONUNBUFFERED=1
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ app/
COPY kb/facts.md kb/left-out.json kb/
COPY docs/v0/heldout-questions.sha256 docs/v0/
# Download the model while building, so a restart does not wait for it.
RUN python -c "from app import embedding; embedding.load()"
COPY --from=web /web/dist web/dist
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
