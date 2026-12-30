# Architecture

![Architecture](images/architecture.png)

Diagram sources are in `docs/diagrams/*.dot` (Graphviz). Regenerate with `dot -Tpng -Gdpi=130 file.dot -o ../images/file.png`.

## Why each layer exists
| Layer | Responsibility | Why here |
|---|---|---|
| React (Vite) | Forms, review screen, decision actions | Token in `sessionStorage`; all calls go to `/api` (Vite proxy in dev, nginx in Docker) so the browser never talks to the agent |
| Spring Boot | AuthN/Z, validation, workflow state, audit, PII masking | The system of record and the trust boundary. The agent is not reachable by users |
| FastAPI + LangGraph | Orchestration of the AI steps | Python has the AI ecosystem; the graph makes steps, retries and fallbacks explicit and testable |
| RAG | Finds the policy sections that apply | Reviewers need citations, not just a verdict |
| LLM gateway | One interface for mock, Anthropic, OpenAI-compatible, Azure OpenAI | Swapping or adding a model changes one file; retries and timeouts live in one place |
| Guardrails | Validate every draft before a human sees it | Models are not trusted to follow instructions |

## The key design decision: rules decide, the model explains
The recommendation comes from deterministic rules over extracted facts:
1. No policy for the CPT code gives `NEEDS_CLINICAL_REVIEW`.
2. Any criterion `NOT_MET` gives `NEEDS_CLINICAL_REVIEW`.
3. Otherwise any `UNKNOWN` gives `INFO_NEEDED`.
4. Otherwise `APPROVE_RECOMMENDED`.

The LLM only writes the summary and rationale. A draft that disagrees with the rules fails the guardrail (`RECOMMENDATION_MISMATCH`). Consequences: the outcome is reproducible, testable without a model, and cannot be changed by prompt injection hidden in the notes. The cost is that the rules must be written per policy; this prototype covers three policies.

## Agent graph
`extract_facts`: rules by default; with `EXTRACTION_MODE=llm` the model returns JSON that is validated with Pydantic, evidence is kept only if it appears verbatim in the notes, and any error falls back to rules.
`retrieve_policy` chooses the policy by CPT, then ranks sections for the query. Index: hashed TF-IDF vectors (1024 dims, unigrams and bigrams), cosine similarity, CPT metadata filter. It runs offline; `embed()` is the swap point for real embeddings or pgvector.
`evaluate_criteria` applies the rules above and attaches evidence and section citations.
`draft` uses a template for `mock`, otherwise a JSON-only prompt that includes the rule outcome.
`guardrails` flags: `SCHEMA_INVALID`, `RECOMMENDATION_MISMATCH`, `DENIAL_LANGUAGE`, `UNKNOWN_REFERENCE`, `PII_DETECTED`. After failure the node retries once with the failed checks as feedback, then falls back to the template (`FALLBACK_USED`).

## Agent graph diagram
![Agent graph](images/agent-graph.png)

## Request lifecycle
![Lifecycle](images/lifecycle.png)

## One request, end to end
![Sequence](images/sequence.png)

## Java AI examples
The Python agent is the tested path. `java-ai/` holds the same "explain and validate" step written with LangChain4j and with Spring AI, to show the pattern in Java. See [JAVA_AI_EXAMPLES](JAVA_AI_EXAMPLES.md).

## API (backend)
| Method and path | Who | Purpose |
|---|---|---|
| `POST /api/auth/login` | public | Returns a JWT |
| `POST /api/requests` | any user | Create |
| `GET /api/requests` | requester: own, reviewer: all | List |
| `GET /api/requests/{id}` | owner or reviewer | Detail with analysis |
| `POST /api/requests/{id}/analyze` | owner or reviewer | Run AI pre-screen |
| `POST /api/requests/{id}/decision` | reviewer, not the submitter | `APPROVE`, `DENY`, `REQUEST_INFO` + reason |
| `GET /api/requests/{id}/audit` | owner or reviewer | Audit trail |

Agent: `POST /v1/analyze` (`X-API-Key`), `GET /health`.

## Security notes
JWT (HS256, 60 min) with role claim; stateless, so CSRF is off and CORS is limited to the frontend origin. Passwords are BCrypt-hashed, and login does one hash comparison whether or not the user exists. Agent key compared in constant time. Error responses never echo request bodies. The agent never logs notes (checked in the live run).

## Known limits
Regex masking cannot catch every name or address, which is why only synthetic data belongs here and why the agent gets age and sex instead of a date of birth. Hashed TF-IDF is lexical, not semantic. Fact extraction by rules handles common phrasing and will miss unusual wording; the result then degrades to `UNKNOWN` and `INFO_NEEDED`, not to a wrong approval.
