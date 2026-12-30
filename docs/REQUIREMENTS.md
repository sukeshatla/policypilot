# Requirements

PolicyPilot is domain-neutral; healthcare prior authorization (PA) is the implemented domain, so the requirements below are written in PA terms. The same shape ("request + written policy + human decision") applies to loan exceptions, procurement approvals or compliance reviews.

## Problem
Health plans must check each prior authorization (PA) request against a coverage policy before a service is approved. Reviewers spend most of their time reading notes to find the same few facts (how long therapy lasted, whether imaging was done, BMI). Requests with missing documentation bounce back and forth. Urgent cases wait in the same queue as routine ones.

## Goal
Pre-screen each request against the policy, show the evidence, and tell the reviewer what is missing, so a human decides faster and with better information. **The AI never approves or denies.**

## Personas
| Persona | Role in the system | Needs |
|---|---|---|
| **Riley, intake coordinator** (`REQUESTER`) | Submits requests for members | Fast submission, quick feedback on what is missing, see only their own requests |
| **Dr. Chen, clinical reviewer** (`REVIEWER`) | Decides every request | A queue that shows urgency, criterion-by-criterion evidence, policy citations, and a clear audit trail |
| **Sam, compliance officer** (not a login in this prototype) | Audits decisions | Every action recorded; proof the AI cannot decide; no PHI in logs |

## User stories and acceptance criteria
**US-1 Submit a request.** As a requester I submit member details, CPT and ICD-10 codes, urgency and clinical notes.
- Invalid CPT (not 5 digits), ICD-10, empty notes, or notes over 20,000 characters are rejected with field-level messages.
- A new request starts as `SUBMITTED` and an audit entry is written.

**US-2 Run the AI pre-screen.** As a requester or reviewer I run an analysis.
- Each policy criterion is shown as `MET`, `NOT_MET` or `UNKNOWN`, with the supporting sentence from the notes and the policy section cited.
- Missing documentation is listed in plain words.
- The result is one of `APPROVE_RECOMMENDED`, `NEEDS_CLINICAL_REVIEW`, `INFO_NEEDED`. There is no "deny" outcome.
- Urgent requests and requests with red flags (for example cauda equina signs) are marked **expedite**.
- If no policy exists for the CPT code, the request goes to clinical review.

**US-3 Decide.** As a reviewer I approve, deny or request information.
- Only a reviewer can decide, and only after an analysis exists.
- A reason is required to deny or request information.
- A reviewer cannot decide a request they submitted.
- Decisions are final for that round; the audit trail records whether the reviewer followed the AI suggestion.

**US-4 Audit.** Every submit, analysis (including failures) and decision is recorded with actor and time. Audit entries never contain notes or identifiers.

**US-5 Privacy.** The agent never receives the member name, member id or date of birth. Notes are masked first (SSN, phone, email, dates, member id, member name), and only age and sex are sent. The agent logs ids and outcomes only.

**US-6 Safe failure.** If the model returns invalid output, uses denial language, changes the recommendation, cites a source that was not retrieved, or leaks an identifier, the draft is retried once and then replaced by a deterministic template. If the agent is down the user gets a clear 502 message and the request stays unchanged.

## Non-functional requirements
- Roles enforced on the server (JWT), not just hidden in the UI. One user cannot read another requester's request (404, not 403, so ids cannot be probed).
- Agent calls have a 2 s connect and 20 s read timeout and are authenticated with a shared key.
- The system works fully offline with the `mock` provider; real providers are optional.
- Policies in this repo are **synthetic** and are not clinical guidance. Use synthetic data only.

## Out of scope (deliberately)
Real EHR or payer integration, real clinical policies, HIPAA compliance program, SSO, appeals workflow, document upload and OCR. See "Production gaps" in the README.
