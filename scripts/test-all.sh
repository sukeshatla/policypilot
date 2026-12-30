#!/usr/bin/env bash
# Runs every test suite. Each part is reported separately so one failure does not hide the others.
cd "$(dirname "$0")/.."
ROOT=$(pwd); fail=0
run() { echo; echo "=== $1 ==="; shift; ( "$@" ) || { echo "FAILED: $*"; fail=1; }; }

run "Agent (pytest)" bash -c "cd '$ROOT/agent' && python3 -m venv .venv >/dev/null 2>&1; . .venv/bin/activate && pip install -q -r requirements.txt && python -m pytest -q"
run "Backend (Maven)" bash -c "cd '$ROOT/backend' && mvn -q -B test"
run "Frontend (typecheck and build)" bash -c "cd '$ROOT/frontend' && npm install --no-audit --no-fund >/dev/null && npm run build"
run "Java AI: LangChain4j explainer" bash -c "cd '$ROOT/java-ai/langchain4j-explainer' && mvn -q -B test"
run "Java AI: Spring AI explainer" bash -c "cd '$ROOT/java-ai/springai-explainer' && mvn -q -B test"

echo; [ $fail -eq 0 ] && echo "ALL SUITES PASSED" || echo "SOME SUITES FAILED (see above)"
exit $fail
