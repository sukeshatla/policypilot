#!/usr/bin/env bash
# Publishes this folder as a new GitHub repo with the GitHub CLI. Usage: scripts/push-to-github.sh policypilot
set -euo pipefail
cd "$(dirname "$0")/.."
NAME=${1:-policypilot}
command -v gh >/dev/null || { echo "Install the GitHub CLI first: brew install gh && gh auth login"; exit 1; }
[ -d .git ] || git init -b main
git add .
echo "Files staged. Check there is no .env, node_modules, .venv or target/:"; git status --short | head -40
read -r -p "Commit and publish as '$NAME'? [y/N] " ok; [ "$ok" = y ] || exit 0
git commit -m "PolicyPilot: human-in-the-loop policy review copilot (Spring Boot, React, LangGraph, RAG)"
gh repo create "$NAME" --public --source=. --push
