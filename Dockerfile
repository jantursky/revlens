FROM oven/bun:1.4 AS web
WORKDIR /web
COPY apps/web/package.json apps/web/bun.lock ./
RUN bun install --frozen-lockfile
COPY apps/web/ ./
RUN bun run build

FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1
COPY pyproject.toml uv.lock ./
COPY packages/revlens packages/revlens
COPY apps/api apps/api
COPY benchmark/pyproject.toml benchmark/
RUN uv sync --frozen --no-dev --package revlens-api
COPY demo demo
COPY corpus/easy/pdf corpus/easy/pdf
COPY benchmark/results benchmark/results
COPY --from=web /web/dist web
RUN useradd --create-home revlens
USER revlens
ENV REVLENS_HOST=0.0.0.0 REVLENS_WEB=/app/web
EXPOSE 8000
CMD ["/app/.venv/bin/python", "-m", "revlens_api.serve"]
