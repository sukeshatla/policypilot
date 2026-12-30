#!/usr/bin/env bash
# Starts the whole stack (Postgres, Python agent, Spring Boot API, React UI) with Docker.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f .env ] || cp .env.example .env
docker info >/dev/null 2>&1 || { echo "Docker is not running. Start Docker Desktop first (macOS: open -a Docker)."; exit 1; }
docker compose up --build
