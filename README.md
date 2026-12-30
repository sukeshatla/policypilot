# PolicyPilot

![ci](https://github.com/YOUR_USERNAME/policypilot/actions/workflows/ci.yml/badge.svg)

**A human-in-the-loop policy review copilot.** Someone submits a request; an AI agent checks it against a written policy, cites the evidence, and lists what is missing; **a human reviewer makes the decision**. The AI recommends, it never approves or denies.

PolicyPilot is a side project (a working prototype). The implemented domain is **healthcare prior authorization**, and the design is domain-neutral: any workflow of the form *"request + written policy, a person must decide"* fits the same pipeline, for example loan exceptions, procurement or expense approvals, and compliance reviews. A new domain is a new folder under `data/` (policy text + criteria), not a rewrite.

![Architecture](docs/images/architecture.png)

## What it shows
- **Agentic workflow** in LangGraph: extract facts, retrieve policy, evaluate criteria, draft, guardrails, retry once, safe fallback.
- **Rules decide, the model explains.** The recommendation is deterministic, so it is reproducible and cannot be changed by text hidden in the input.
- **RAG with citations**: policy sections retrieved with a metadata filter and cited next to each criterion.
- **Guardrails** on every draft: schema, recommendation must match the rules, no denial language, only real references, no PII.
- **Enterprise Java**: Spring Boot 3 on Java 21, JWT roles, Flyway, JPA, audit trail, PII masking, global error handling.
- **React + TypeScript (Vite)** UI for submitting, reviewing and deciding.
- **Java AI examples**: the same "explain and validate" step written with **LangChain4j** and with **Spring AI** (`java-ai/`).
- **LLM gateway**: mock (default, no key), Anthropic, OpenAI-compatible, Azure OpenAI.

## Stack
| Layer | Technology | Why |
|---|---|---|
| UI | React 19, TypeScript, Vite | Small, fast, no server-side rendering needed |
| API and workflow | Spring Boot 3.4, Java 21, PostgreSQL, Flyway | System of record, trust boundary, audit |
| AI agent | Python 3.12, FastAPI, LangGraph | Where the AI ecosystem is; the graph makes retries and fallbacks explicit |
| Java AI examples | LangChain4j 1.x, Spring AI | The same explainer pattern in Java |
| Ops | Docker Compose, GitHub Actions | One command to run, CI on every push |

## Repo layout
```
agent/        Python FastAPI + LangGraph (RAG, rules, LLM gateway, guardrails) + pytest
backend/      Spring Boot API (auth, workflow, audit, PII masking) + JUnit
frontend/     React + Vite UI
java-ai/      LangChain4j and Spring AI explainer examples (standalone Maven modules)
data/         Synthetic policies, criteria and 8 sample requests
scripts/      start.sh, test-all.sh, smoke.sh, push-to-github.sh
docs/         REQUIREMENTS, ARCHITECTURE, JAVA_AI_EXAMPLES, PROJECT_QA (+ diagrams)
```

## Quick start
```bash
scripts/start.sh                # or: cp .env.example .env && docker compose up --build
```
Open http://localhost:3000 and sign in with a test account: `requester` / `requester123` or `reviewer` / `reviewer123`. The default `mock` provider needs no API key and no network.

With the stack up, `scripts/smoke.sh` runs the whole flow from the command line (login, create, analyze, a blocked decision, a reviewer decision, audit).

To use a real model set `LLM_PROVIDER=anthropic` (or `openai`, `azure-openai`) and the matching key in `.env`. Optionally set `EXTRACTION_MODE=llm`.

## Run each service without Docker
```bash
# 1. Agent  (Python 3.12+)
cd agent && python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt && uvicorn app.main:app --port 8000

# 2. Database
docker run -d --name pp-db -p 5432:5432 -e POSTGRES_DB=priorauth -e POSTGRES_USER=priorauth -e POSTGRES_PASSWORD=priorauth postgres:16

# 3. Backend  (JDK 21, Maven)
cd backend && mvn spring-boot:run

# 4. Frontend (Node 20+), proxies /api to localhost:8080
cd frontend && npm install && npm run dev      # http://localhost:3000
```

## Walkthrough
1. Sign in as `requester`, choose **Load a sample**, submit, click **Run analysis**.
2. Compare the four samples: complete documentation (approval suggested), missing therapy history (`INFO_NEEDED`), urgent red flag (expedited), BMI above limit (`NEEDS_CLINICAL_REVIEW`).
3. Sign in as `reviewer`, open the request, read criteria and citations, then decide. Deny and request-info need a reason.
4. Open the audit trail.

## Tests
```bash
scripts/test-all.sh                                   # everything, reported separately
cd agent    && python -m pytest -q                    # 47 tests, no network or API key
cd backend  && mvn test                               # unit tests + full-stack MockMvc on H2
cd frontend && npm run typecheck && npm run build
cd java-ai/langchain4j-explainer && mvn test          # 5 tests with a scripted fake model
cd java-ai/springai-explainer    && mvn test          # 5 tests with a scripted fake model
```

## Verification status
| Part | Status |
|---|---|
| Agent: 47 pytest tests, plus a live HTTP check (401 without key, notes absent from logs) | Run and passing |
| Backend: 17 tests (unit and full-stack MockMvc on H2) | Run and passing |
| Frontend (Vite): typecheck and production build | Run and passing |
| CI on GitHub Actions: agent, backend, frontend | Passing on the previous (Next.js) frontend; re-check after pushing this version |
| Docker Compose stack end to end | Verified on the previous frontend; re-run `scripts/start.sh` with this one |
| **Java AI examples (LangChain4j, Spring AI)** | **Written, not yet compiled or run.** Run `mvn test` in each folder. Fix any version or API drift, then update this row |
| Anthropic, OpenAI, Azure providers | **Not run against live keys.** Tests use the mock provider and a scripted fake model |

Update the last rows to match what you actually ran on your machine before you present this.

## Production gaps (say these out loud)
Real identity provider (OIDC/SSO) instead of seeded test users; a BAA and data-handling review before any real PHI goes to a model vendor; real embeddings (pgvector) instead of hashed TF-IDF; evaluation on real, labeled data; regex PII masking is a safety net, not a guarantee; appeals, document upload and OCR; rate limiting and tracing.

> Policies are synthetic and are not clinical guidance. Use synthetic data only.

## Docs
[REQUIREMENTS](docs/REQUIREMENTS.md) · [ARCHITECTURE](docs/ARCHITECTURE.md) · [JAVA_AI_EXAMPLES](docs/JAVA_AI_EXAMPLES.md) · [PROJECT_QA](docs/PROJECT_QA.md)
