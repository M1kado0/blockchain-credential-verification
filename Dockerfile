FROM node:20.19.0-bookworm-slim AS node
FROM python:3.12.10-slim-bookworm
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm
COPY --from=ghcr.io/astral-sh/uv:0.12.18 /uv /uvx /usr/local/bin/
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends build-essential && rm -rf /var/lib/apt/lists/*
COPY package.json package-lock.json pyproject.toml uv.lock .python-version ./
RUN npm ci --ignore-scripts && uv sync --frozen
COPY . .
RUN npm run compile && uv run pytest tests -q
CMD ["uv", "run", "python", "-m", "src.demo"]
