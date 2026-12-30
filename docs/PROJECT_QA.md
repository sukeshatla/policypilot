---
title: "PolicyPilot: Project Questions and Answers"
---

# PolicyPilot: project Q&A

How to use this: read Part 1 and Part 2 until you can say them without notes. Everything else is reference for follow-up questions. Answers are written the way you would say them, in first person, and stay inside what is true. Where something is not done or not tested, the answer says so; say it the same way.

**Honest status to remember**

- Verified by me: agent tests (47), backend tests (17), frontend typecheck and build, Docker stack end to end (on the previous frontend), CI green.
- Not verified: live calls to Anthropic, OpenAI or Azure; the LangChain4j and Spring AI modules until I run `mvn test` myself.
- It is a side project (prototype), with synthetic data and synthetic policies. It is not in production and I never say it is.

---

# Part 1. The pitch

## Q1. What is PolicyPilot, in 30 seconds?
It is a side project I built: a human-in-the-loop copilot that checks a request against a written policy. A requester submits a request, an AI agent extracts the facts, finds the relevant policy sections, evaluates each criterion as met, not met or unknown, cites the evidence, and lists what is missing. A human reviewer then makes the decision. The AI can recommend but never approve or deny. The implemented domain is healthcare prior authorization, but the design is domain-neutral.

## Q2. What problem does it solve?
In prior authorization, reviewers spend most of their time reading notes to find the same few facts: how long therapy lasted, whether imaging was done, what the BMI is. Incomplete requests bounce back and forth, and urgent ones wait in the same queue as routine ones. The prototype pre-screens each request, shows the evidence per criterion, flags what is missing and marks urgent cases, so the human decides faster and with better information.

## Q3. Why healthcare prior authorization?
It is a clean example of a regulated, high-stakes workflow where "the AI decides" is unacceptable, so the design has to be about control: human decision, audit trail, privacy, safe failure. That makes it a good showcase for enterprise AI. I also work in financial services, where the same shape exists (loan exceptions, approvals, compliance reviews), so I kept the design domain-neutral.

## Q4. How is it domain-neutral if it only handles prior authorization?
The pipeline never assumes healthcare. It takes a request, finds the applicable policy by a key (here the CPT code), evaluates criteria defined as data, and produces a recommendation from rules. Healthcare specifics live in `data/` (policy text and criteria JSON) and in the fact extractor for clinical phrasing. A new domain means a new policy folder, new criteria and new extraction patterns. I have only implemented healthcare; I would not claim the others work without that extension work.

## Q5. What was your role? Did you build all of it?
It is my own side project, built end to end: requirements, the agent, the Spring Boot backend, the React UI, tests, Docker and CI. I used AI assistance while building, the way I would use any tool, and I can explain and defend every design decision in it.

## Q6. What is the single most important design decision?
Rules decide, the model explains. The recommendation comes from deterministic criteria over extracted facts. The LLM only writes the summary text, and a guardrail rejects any draft that disagrees with the rules. That makes outcomes reproducible, testable without a model, and immune to prompt injection hidden in the notes.

---

# Part 2. Architecture

## Q7. Walk me through the architecture.
A React app talks only to the Spring Boot API. Spring Boot is the system of record and the trust boundary: it handles login with JWT roles, validation, the workflow state, the audit trail and PII masking, and it stores everything in PostgreSQL with Flyway migrations. When someone runs an analysis, the backend masks PII in the notes and calls a separate Python service with the masked notes plus age and sex, authenticated with an API key. The Python service runs a LangGraph graph: extract facts, retrieve policy sections with RAG, evaluate criteria with rules, draft the explanation through an LLM gateway, then guardrails. The result goes back to the backend, which stores it and writes the audit entry. The browser never talks to the agent.

## Q8. Why separate services instead of one application?
Each part has a different job and a different best tool. Java is strong for the system of record: security, transactions, audit. Python is where the AI ecosystem is. Separating them also means the agent can be scaled, replaced or tested on its own, and it is not reachable by users, which keeps the trust boundary in one place. The cost is one more network hop and one more thing to deploy; for a prototype I accept that, and it is just one internal call.

## Q9. Why Python for the agent if you are a Java developer?
Because the tested, working agent is in Python (FastAPI and LangGraph), and the ecosystem for agent orchestration is most mature there. I did not want to claim Java for something I had not tested. I also wrote the explain-and-validate step in Java with LangChain4j and Spring AI to show the pattern in Java. The honest line is: Java for the enterprise parts, Python for the agent, and Java AI examples to show the equivalent.

## Q10. Why React with Vite and not Next.js?
Next.js adds server rendering and a Node server I did not need. This is an authenticated single-page app talking to an API. Vite plus React gives a small static build, fast dev server, and in Docker it is just static files behind nginx that proxies `/api` to the backend. Fewer moving parts.

## Q11. How does the frontend reach the backend?
Everything goes through `/api` on the same origin. In development the Vite dev server proxies `/api` to `localhost:8080`. In Docker, nginx on port 3000 serves the built files and proxies `/api/` to `backend:8080`. Same origin means no CORS surprises, and the browser never learns the agent's address.

## Q12. What does each layer own?
React: forms, review screen, decision actions, token in `sessionStorage`. Spring Boot: authentication and authorization, validation, workflow state, audit, PII masking, persistence. Python agent: orchestration of the AI steps. RAG: finding the policy sections that apply, so reviewers get citations. LLM gateway: one interface over multiple model providers. Guardrails: validating every draft before a human sees it.

## Q13. Show me the request lifecycle.
Status goes `SUBMITTED` after creation, `ANALYZED` after the agent runs, then a reviewer sets `APPROVED`, `DENIED` or `INFO_REQUESTED`. From `INFO_REQUESTED` the request can be analyzed again after more information arrives. Every transition writes an audit entry with actor and time.

## Q14. What are the backend endpoints?
`POST /api/auth/login` returns a JWT. `POST /api/requests` creates a request. `GET /api/requests` lists them (requesters see their own, reviewers see all). `GET /api/requests/{id}` gives detail with the analysis. `POST /api/requests/{id}/analyze` runs the AI pre-screen. `POST /api/requests/{id}/decision` takes `APPROVE`, `DENY` or `REQUEST_INFO` plus a reason, reviewers only and never the submitter. `GET /api/requests/{id}/audit` returns the trail. The agent exposes `POST /v1/analyze` with `X-API-Key` and `GET /health`.

## Q15. How would you scale it?
The backend and the agent are stateless, so I would run multiple instances behind a load balancer. The agent's cost is mostly model latency, so I would add a queue and make analysis asynchronous: the request is accepted, a worker calls the agent, and the UI polls or gets pushed an update. PostgreSQL gets read replicas and indexes on status and owner. The retrieval index moves from in-memory to pgvector or a vector service. I would add rate limiting, tracing and per-tenant limits. None of that is built; the prototype runs synchronous calls with a 20 second read timeout.

## Q16. What would a production deployment look like?
Containers on Kubernetes or a managed container service, secrets from a vault rather than environment files, OIDC/SSO for identity, a managed PostgreSQL, the agent on a private network reachable only from the backend, model access through a vendor with a signed data-handling agreement, centralized logging that excludes clinical content, metrics and traces, and a CI/CD pipeline with image scanning.

---

# Part 3. The agent

## Q17. Describe the LangGraph graph.
Five nodes in order: `extract_facts`, `retrieve_policy`, `evaluate_criteria`, `draft`, `guardrails`. After guardrails there is a conditional edge: pass means done, fail with retries left goes back to `draft` once with the failed checks as feedback, fail with none left goes to a template fallback. The state is a typed object carried between nodes.

## Q18. Why LangGraph instead of a plain function chain?
The graph makes the control flow explicit: the retry loop and the fallback are edges, not nested try/except. Each node is separately testable, state is typed, and I can see and draw the flow. For a linear five-step pipeline a plain function would work; I chose the graph because of the conditional retry and because it scales to more steps, such as a human-approval interrupt later.

## Q19. Is it really "agentic"? The steps are fixed.
Fair question. It is a workflow with agentic elements, not an open-ended autonomous agent. The steps are predetermined on purpose, because in a regulated setting I want predictability. What is agent-like is the orchestration of tools and models over state, the conditional retry using feedback, and the fallback decision. I describe it as an agentic workflow with a human in the loop, and I would say the same in an interview rather than overselling it.

## Q20. How are facts extracted?
By default with rules: patterns that find things such as duration of conservative therapy, prior imaging, BMI, handling negation ("no prior MRI"), number words ("six weeks") and unit conversion (months to weeks). With `EXTRACTION_MODE=llm` the model returns JSON validated with Pydantic, and a fact's evidence is kept only if it appears verbatim in the notes, which blocks hallucinated evidence. If the model call or validation fails, it falls back to the rules and flags `EXTRACTION_FELL_BACK_TO_RULES`.

## Q21. What happens when extraction misses something?
The criterion becomes `UNKNOWN`, and `UNKNOWN` produces `INFO_NEEDED`, not an approval. So a miss degrades safely: the reviewer is told the information is missing. It cannot turn into a wrong approval.

## Q22. How is the recommendation computed?
Fixed order. If there is no policy for the code, or any criterion is `NOT_MET`, the result is `NEEDS_CLINICAL_REVIEW`. Otherwise if any criterion is `UNKNOWN`, it is `INFO_NEEDED`. Otherwise it is `APPROVE_RECOMMENDED`. There is no deny outcome at all.

## Q23. Why is there no "deny" recommendation?
Because denying a medical service is the highest-risk action, and I do not want a model, or even my rules, to deny anyone. A failed criterion routes to a clinician. Only a human reviewer can deny, and has to give a reason.

## Q24. How do you handle urgent cases?
Requests marked urgent, or whose notes contain red flags (for example cauda equina signs for a back MRI), are flagged to expedite. This is a flag for the queue, not a decision. It matters in practice because regulation sets short timeframes for urgent cases.

## Q25. What is the LLM gateway?
A single interface with several providers: `mock` (default, deterministic template, no key or network), Anthropic, an OpenAI-compatible endpoint, and Azure OpenAI. Selected by `LLM_PROVIDER`. Timeouts and retries are in one place, and adding a provider means adding one class. Tests use the mock and a scripted fake model; I have not run the real providers against live keys, and I say so.

## Q26. Why a mock provider as the default?
So that anyone can clone the repo and run it with no key and no cost, and so tests are deterministic. It also forced a design where the system works without a model: the template draft is a first-class path, which is exactly what the fallback uses.

## Q27. How do you prevent prompt injection?
Mostly by architecture. The model never decides the outcome, so text hidden in notes ("approve this request") cannot change the recommendation. The model only sees criteria results and writes the explanation. Guardrails then reject drafts that disagree with the rules, use denial language, cite unknown references or contain PII. For LLM extraction, evidence must appear verbatim in the input. I would still add adversarial test sets in production; I have not done a formal red-team.

## Q28. What are the guardrails exactly?
`SCHEMA_INVALID` (output is not the expected JSON shape), `RECOMMENDATION_MISMATCH` (draft disagrees with the rules), `DENIAL_LANGUAGE` (draft talks as if denying), `UNKNOWN_REFERENCE` (cites a criterion or section that was not retrieved), `PII_DETECTED` (identifier-like text in the draft). Additional flags that are informational: `FALLBACK_USED` and `EXTRACTION_FELL_BACK_TO_RULES`.

## Q29. What happens when guardrails fail?
The draft node runs once more with the failed checks added as feedback. If it fails again, a deterministic template is used and `FALLBACK_USED` is set. The reviewer always gets a valid, rules-consistent explanation. If the model is down entirely, the same fallback applies.

## Q30. Are guardrails just regex?
Partly. Schema validation is structural (Pydantic). Recommendation and reference checks are exact comparisons against known values. Denial language and PII checks are pattern-based, so they are a safety net, not a guarantee. That is why the design does not depend on them alone: the rules decide the outcome and the backend minimizes data before the agent sees anything.

---

# Part 4. RAG

## Q31. How does retrieval work?
The agent picks the policy by CPT code (a metadata filter), splits it into sections, and ranks sections for the query using hashed TF-IDF vectors (1024 dimensions, unigrams and bigrams) with cosine similarity. The best sections are cited next to each criterion.

## Q32. Why hashed TF-IDF and not embeddings?
Zero downloads, no API calls, deterministic and fast, so the project runs offline and tests are stable. It is lexical, not semantic, which I state as a limit. The `embed()` function is the one swap point; in production I would use real embeddings with pgvector and a proper evaluation set.

## Q33. Why filter by CPT before ranking?
Because the policy is determined by the procedure code, not by similarity. Filtering first means a lumbar MRI request can never be matched to a knee policy because of similar words. Metadata filtering for things that are known, similarity for things that are not.

## Q34. Is RAG even needed with only three policies?
For three short policies you could pass everything to the model. The point of RAG here is the citations and the structure: it is the pattern that scales to hundreds of policies, and the retrieval step produces the evidence references that the guardrail checks against. I would say it is a deliberate prototype of the pattern, not a necessity at this size.

## Q35. How would you evaluate retrieval quality?
Build a labeled set of requests with the correct policy sections, measure recall at k and the rate of correct citations, and track it in CI so a change to chunking or embeddings cannot silently regress. I have tests for ranking and for the CPT filter; I do not have a large labeled set.

---

# Part 5. Security and privacy

## Q36. How does authentication work?
Login returns a JWT (HS256, 60 minutes) with a role claim, either `REQUESTER` or `REVIEWER`. The backend is stateless; every request is checked by a filter. Passwords are BCrypt hashed. Login performs one hash comparison whether or not the user exists, to avoid revealing which usernames are valid by timing.

## Q37. How do you prevent a user reading someone else's request?
Authorization is checked on the server. A requester only sees their own requests. If a user asks for a request that is not theirs, the API returns 404, the same as for a request that does not exist, so ids cannot be probed.

## Q38. What stops a reviewer rubber-stamping their own request?
A reviewer cannot decide a request they submitted. Also only reviewers can decide, only after an analysis exists, and denying or requesting information requires a reason. The audit entry records whether the reviewer followed the AI suggestion.

## Q39. How do you protect sensitive data?
Data minimization. The backend masks identifiers in the notes (SSN, phone, email, dates, member id, member name) and sends the agent only age and sex, never name, member id or date of birth. The agent logs ids and outcomes, never notes. Audit entries contain no notes or identifiers. I verified in a live run that notes do not appear in the agent logs.

## Q40. Is regex masking enough?
No, and I say so. It cannot catch every name or address, which is why the design minimizes what is sent and why only synthetic data belongs in the prototype. For real data I would need a proper PII/PHI detection service, a data-handling review and a signed agreement with the model vendor before any real data goes to a model.

## Q41. How is the agent protected?
It is not exposed to users and requires an API key, compared in constant time. It runs on the internal network only. In production I would add mutual TLS or network policies.

## Q42. What about CSRF and CORS?
Authentication uses a bearer token, not cookies, so CSRF is not applicable and is turned off. CORS is limited to the frontend origin, and with the proxy the frontend and API share an origin anyway.

## Q43. Where is the token stored? Is that safe?
In `sessionStorage`, so it is cleared when the tab closes. That is simple but exposed to XSS, which is a known trade-off. For production I would use short-lived access tokens with an httpOnly cookie via an identity provider.

## Q44. Is it HIPAA compliant?
No, and I do not claim that. HIPAA compliance is a program (policies, training, agreements, access controls, breach processes), not a property of code. The prototype uses synthetic data and demonstrates design choices that support compliance: minimum necessary data, audit, role-based access and no PHI in logs.

## Q45. What errors does the API return?
A global exception handler returns a consistent error shape and never echoes request bodies. Validation failures return field-level messages. If the agent is down the user gets a clear 502 message and the request stays unchanged.

---

# Part 6. Backend (Java and Spring Boot)

## Q46. What is in the backend stack?
Spring Boot 3.4 on Java 21, Spring Security with a JWT filter, Spring Data JPA, PostgreSQL, Flyway for migrations, bean validation, and JUnit with MockMvc on H2 for tests.

## Q47. Why Flyway?
Schema changes are versioned SQL files that run in order and are recorded, so every environment gets the same schema and changes are reviewable in git. Hibernate auto-DDL is convenient but not something I would trust to evolve a production schema.

## Q48. How is the agent called, and what if it is slow?
Through an `AgentClient` with a 2 second connect and 20 second read timeout and the API key header. On timeout or error the backend records a failed analysis in the audit trail, returns a clear error, and leaves the request unchanged so the user can retry.

## Q49. You mentioned `TransactionTemplate`. Why?
`@Transactional` works through a proxy, so a call from one method to another in the same class bypasses it (self-invocation). I need the database write and audit entry to be atomic but the agent call to happen outside a transaction, so I used `TransactionTemplate` explicitly for the write part. That avoids holding a database transaction open during a slow network call.

## Q50. How do you keep the audit trail trustworthy?
Entries are append-only in the application, written in the same transaction as the state change, with actor and timestamp. They contain ids and actions only. For stronger guarantees in production I would use a write-once store or database permissions that forbid updates and deletes.

## Q51. How do you test the backend?
Unit tests for the PII masker and workflow rules, and full-stack MockMvc tests on H2 that exercise login, role enforcement, create, analyze (with a stubbed agent), decision rules, the 404-for-not-yours behavior and the audit trail. 17 tests pass.

## Q52. What does the PII masker do with names?
It masks each word of known name tokens, so a hyphenated name like "Lopez-Garcia" becomes "[NAME]-Garcia" after the first part is masked. Over-masking is the safe direction, so I fixed the test expectation instead of loosening the code.

## Q53. Why not use Spring Boot for the AI part too?
I can, and the Java AI examples show how. But the tested agent is Python, and rewriting a working, tested pipeline just to change language would add risk without adding value. The honest design is the best tool per layer.

---

# Part 7. Java AI examples: LangChain4j and Spring AI

## Q54. Did you integrate Spring AI and LangChain4j?
I wrote two small standalone modules that implement the explain-and-validate step with each: one with LangChain4j (`AiServices`) and one with Spring AI (`ChatClient`). They are tested with scripted fake models. I will only say "I integrated" after they pass on my machine, and I describe them as examples next to the Python agent, not as the production path.

## Q55. How does the LangChain4j module work?
`ExplanationWriter` is an interface with `@SystemMessage` and `@UserMessage` annotations. `AiServices.create(ExplanationWriter.class, chatModel)` builds a proxy that formats the prompt, calls the model and returns a string. `Explainer` calls it, runs `DraftGuard` on the text, and returns either the draft or a template with the flags.

## Q56. How does the Spring AI module work?
`ChatClient.builder(chatModel).defaultSystem(...).build()` then `client.prompt().user(text).call().content()`. In a Spring Boot app the builder is auto-configured from properties; I build it by hand so tests do not need a Spring context.

## Q57. What is DraftGuard, and why is it not a framework feature?
A plain Java class with static checks: empty text, denial language, criterion ids that were not in the input (regex for ids like `LSM-C1`), and PII-like patterns. It is plain Java on purpose: validation is business logic that must not depend on which AI framework is in use.

## Q58. LangChain4j or Spring AI, which would you choose?
If the app is already Spring Boot, Spring AI fits naturally with auto-configuration, properties and observability. If it is not on Spring, or the team prefers the interface-proxy style, LangChain4j. Both support multiple providers. For a new Spring Boot service I would start with Spring AI.

## Q59. How do you test code that calls an LLM?
With a scripted fake model that returns canned text, so I can prove each branch: good draft passes, denial language falls back, unknown id falls back, PII falls back, outage falls back. Real-model quality is a separate evaluation concern, and I have not run live evaluations.

## Q60. What would the Spring AI version look like inside Spring Boot with tools or RAG?
A `ChatClient` with an advisor for retrieval (a `VectorStore` such as pgvector), and tool functions exposed as beans for lookups. The rules engine would stay as plain Java and run before the model call. I have not built that; it is the natural next step.

---

# Part 8. Frontend

## Q61. What does the UI do?
Login, a list of requests, a new request form with loadable synthetic samples, and a detail page that shows the criteria with status, evidence and citations, the expedite flag, the draft explanation, the audit trail, and decision buttons for reviewers.

## Q62. How is state and routing handled?
React Router for pages, a small API module wrapping `fetch` with the token, and local component state. No global state library, because the app does not need one.

## Q63. How do you keep the UI from hiding authorization problems?
I treat the UI as a convenience only. Buttons are hidden by role, but the server enforces every rule, so calling the API directly gives the same 403 or 404.

## Q64. Is it built with TypeScript strictly?
Yes. `npm run typecheck` runs `tsc --noEmit` and the production build runs the typecheck first; CI runs both.

---

# Part 9. Testing, CI and delivery

## Q65. How is it tested overall?
Agent: 47 pytest tests covering all 8 sample outcomes, retrieval ranking and CPT filtering, extraction edge cases (negation, number words, months to weeks), every guardrail, retry and fallback with a scripted model, a provider outage, anti-hallucination for LLM extraction, and API key enforcement. Backend: 17 tests. Frontend: typecheck and build. Java AI modules: 5 tests each, to be run.

## Q66. What did you actually verify end to end?
I ran the agent live: 401 without a key, correct analysis with a key, no clinical notes in logs. I ran `mvn test` and the Docker Compose stack on my machine and exercised the flow in the browser. CI ran green for agent, backend and frontend. I did not run live provider calls.

## Q67. What does CI do?
GitHub Actions runs the agent tests on Python 3.12, `mvn verify` on Java 21, frontend `npm ci`, typecheck and build, and the two Java AI modules.

## Q68. How would you add CD?
Build and scan images on merge to main, push to a registry, deploy to a staging environment with smoke tests (the repo has a smoke script), then promote with approval. Database migrations run through Flyway at startup or as a separate job.

## Q69. What is in Docker Compose?
PostgreSQL, the Python agent, the Spring Boot backend and the nginx-served React frontend on port 3000, with health checks and ordering so the backend waits for the database.

## Q70. How did you test with synthetic data?
Eight sample requests cover complete documentation, missing therapy history, urgent red flag, BMI above limit and other cases. They are used in agent tests and in the UI's sample loader.

---

# Part 10. Limits, trade-offs and "what would you change"

## Q71. What are the biggest limitations?
Policies are synthetic and cover three procedures. Rules must be written per policy. Retrieval is lexical. Extraction by rules handles common phrasing and misses unusual wording. PII masking is regex. No SSO, no document upload or OCR, no appeals, no rate limiting or tracing. Real providers are not tested with live keys.

## Q72. What would you do first to take it toward production?
Replace seeded users with OIDC, get a data-handling review and agreement before any real data, add real embeddings and a labeled evaluation set, add tracing and rate limiting, make analysis asynchronous, and put the agent behind network policies.

## Q73. Why rules for criteria and not just ask the LLM to evaluate them?
Reproducibility, testability and auditability. A regulator or reviewer can ask why a decision was recommended and I can point at a rule and a sentence of evidence. An LLM judging criteria can be right most of the time but cannot be unit tested to the same standard, and it is the part most exposed to prompt injection. A hybrid is possible later: the LLM proposes facts with verbatim evidence, rules still decide.

## Q74. What if the rules are wrong?
Then the system is consistently wrong, which is at least visible and fixable in one place with a test. That is why a human reviews everything and why criteria would be maintained by clinical staff with versioning in production.

## Q75. How would you measure whether it helps?
Reviewer time per request, rate of requests bounced for missing information, agreement rate between AI suggestion and reviewer decision (the audit already records whether the suggestion was followed), and time to decision for urgent cases. I would also watch for automation bias, where reviewers accept suggestions without reading.

## Q76. How would you handle automation bias?
Show evidence and citations before the recommendation, require a reason for deny and info requests, sample reviews for quality, and track agreement rates; if agreement approaches 100 percent without time spent reading, that is a warning sign.

## Q77. How would you add a new domain, such as loan exceptions?
Add a policy folder with the policy text and criteria JSON, write fact-extraction patterns or enable LLM extraction for those facts, add sample requests and tests, and adjust the request fields. The graph, guardrails, gateway, backend workflow and UI stay the same.

## Q78. What would you do differently if you started again?
Build an evaluation set earlier, so I could measure extraction and retrieval from the first version, and design the analysis call as asynchronous from the beginning.

## Q79. How does this relate to regulation such as CMS-0057-F?
The rule pushes payers toward faster decisions and API-based prior authorization, with a decision timeframe of 72 hours for urgent and 7 days for standard requests, with API requirements effective January 1, 2027. My prototype is not an implementation of that rule. It illustrates the kind of tooling that helps reviewers meet short timeframes and keeps a human decision. If asked for details, I would say I would check the current rule text.

---

# Part 11. Behavioral framing

## Q80. Tell me about a hard decision you made on this project.
Whether to let the model produce the recommendation. The model could do it with less code, but I could not make it reproducible or safe against injected text. I chose rules for the decision and the model only for the explanation, and added guardrails to enforce that boundary. It cost extra work writing criteria, and it gave me tests I can trust.

## Q81. Tell me about a bug or mistake you caught.
A test expected "Lopez-Garcia" to keep its second part, but the masker masks each word of a known name. I realized over-masking is the safe direction and fixed the test, not the code. Another: in Java, a call between methods in the same class skipped `@Transactional`, which I solved with `TransactionTemplate`.

## Q82. How do you explain AI risk to non-technical stakeholders?
Models are fluent but not reliable, so I put them where an error is cheap and visible (writing an explanation) and keep decisions in rules and people. Then I show them the audit trail and the fallback behavior so the controls are concrete.

## Q83. Why did you build this side project?
To show I can take an AI workflow from idea to a tested, runnable system the way an enterprise would need it: with security, audit, privacy and safe failure, not only a model call.

## Q84. What do you want to learn next from it?
Proper evaluation of retrieval and extraction quality, asynchronous processing at scale, and running the Spring AI version with a vector store and tool calling.

---

# Part 12. Quick reference

**One-line summary:** Human-in-the-loop policy review copilot. React and Spring Boot front the system of record; a Python LangGraph agent extracts facts, retrieves policy with RAG, applies rules, drafts an explanation through an LLM gateway and validates it with guardrails. The AI recommends, a person decides.

**Numbers:** 3 synthetic policies, 8 sample requests, agent 47 tests, backend 17 tests, Java AI modules 5 tests each, JWT 60 min, agent timeouts 2 s connect and 20 s read, TF-IDF 1024 dimensions.

**Recommendations:** `APPROVE_RECOMMENDED`, `NEEDS_CLINICAL_REVIEW`, `INFO_NEEDED`. **Criterion statuses:** `MET`, `NOT_MET`, `UNKNOWN`. **Request statuses:** `SUBMITTED`, `ANALYZED`, `APPROVED`, `DENIED`, `INFO_REQUESTED`. **Roles:** `REQUESTER`, `REVIEWER`.

**Guardrail flags:** `SCHEMA_INVALID`, `RECOMMENDATION_MISMATCH`, `DENIAL_LANGUAGE`, `UNKNOWN_REFERENCE`, `PII_DETECTED`, `FALLBACK_USED`, `EXTRACTION_FELL_BACK_TO_RULES`.

**Never say:** "in production", "HIPAA compliant", "the AI approves", "tested with GPT or Claude live", or "I integrated Spring AI" before the module tests pass on my machine.

**Always say:** "side project", "synthetic data", "rules decide, the model explains", "a human makes the decision".

# Diagrams

![Architecture](images/architecture.png)

![Agent graph](images/agent-graph.png)

![Request lifecycle](images/lifecycle.png)

![One request end to end](images/sequence.png)
