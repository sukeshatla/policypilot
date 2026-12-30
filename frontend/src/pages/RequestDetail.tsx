import { Link, useParams } from "react-router-dom";
import { useCallback, useEffect, useState } from "react";
import Shell from "@/components/Shell";
import { RecommendationBadge, StatusBadge } from "@/components/Badges";
import { api } from "@/lib/api";
import type { AuditEntry, DecisionType, RequestView, Session } from "@/lib/types";

const ICON = { MET: "Met", NOT_MET: "Not met", UNKNOWN: "Unknown" } as const;

function Detail({ id, session }: { id: string; session: Session }) {
  const [req, setReq] = useState<RequestView | null>(null);
  const [audit, setAudit] = useState<AuditEntry[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [reason, setReason] = useState("");
  const [showNotes, setShowNotes] = useState(false);

  const load = useCallback(async () => {
    try {
      const [r, a] = await Promise.all([api.get(id), api.audit(id)]);
      setReq(r); setAudit(a);
    } catch (e) { setError((e as Error).message); }
  }, [id]);

  useEffect(() => { void load(); }, [load]);

  async function run(fn: () => Promise<RequestView>) {
    setBusy(true); setError(null);
    try { setReq(await fn()); setAudit(await api.audit(id)); setReason(""); }
    catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  }

  if (error && !req) return <p className="error" role="alert">{error}</p>;
  if (!req) return <p className="muted">Loading...</p>;

  const a = req.analysis;
  const canAnalyze = ["SUBMITTED", "ANALYZED", "INFO_REQUESTED"].includes(req.status);
  const canDecide = session.role === "REVIEWER" && req.status === "ANALYZED" && req.createdBy !== session.username;
  const decide = (d: DecisionType) => run(() => api.decide(id, d, reason));

  return (
    <>
      <p><Link to="/">Back to list</Link></p>
      <h1>{req.serviceDescription} <span className="muted">CPT {req.cpt}</span></h1>
      <p><StatusBadge status={req.status} /> {req.urgency === "URGENT" && <strong className="urgent">URGENT</strong>}</p>
      {error && <p className="error" role="alert">{error}</p>}

      <section className="card">
        <h2>Request</h2>
        <dl className="facts">
          <dt>Member</dt><dd>{req.memberName} <span className="muted">{req.memberId}</span></dd>
          <dt>Born / sex</dt><dd>{req.dateOfBirth} / {req.sex ?? "n/a"}</dd>
          <dt>Diagnosis</dt><dd>{req.icd10.join(", ")}</dd>
          <dt>Submitted by</dt><dd>{req.createdBy}, {new Date(req.createdAt).toLocaleString()}</dd>
        </dl>
        <button className="link" onClick={() => setShowNotes((s) => !s)}>{showNotes ? "Hide" : "Show"} clinical notes</button>
        {showNotes && <pre className="notes">{req.clinicalNotes}</pre>}
      </section>

      <section className="card">
        <div className="row">
          <h2>AI pre-screen</h2>
          {canAnalyze && <button onClick={() => run(() => api.analyze(id))} disabled={busy}>{busy ? "Analyzing..." : a ? "Re-run analysis" : "Run analysis"}</button>}
        </div>
        {!a && <p className="muted">No analysis yet. The pre-screen checks the notes against the coverage policy and suggests a next step. A human always makes the decision.</p>}
        {a && (
          <>
            <p><RecommendationBadge rec={a.recommendation} /> {a.expedite && <strong className="urgent">Expedite</strong>} <span className="muted">Evidence score {Math.round(a.evidenceScore * 100)}%</span></p>
            <p>{a.summary}</p>
            {a.criteria.length > 0 && (
              <table>
                <thead><tr><th>Criterion</th><th>Result</th><th>Why</th><th>Policy</th></tr></thead>
                <tbody>
                  {a.criteria.map((c) => (
                    <tr key={c.id}>
                      <td><strong>{c.id}</strong> {c.text}</td>
                      <td><span className={`badge crit-${c.status.toLowerCase()}`}>{ICON[c.status]}</span></td>
                      <td>{c.reason}{c.evidence && <blockquote>{c.evidence}</blockquote>}</td>
                      <td>{c.citations.join(", ")}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
            {a.missingInformation.length > 0 && (
              <><h3>Missing information</h3><ul>{a.missingInformation.map((m) => <li key={m}>{m}</li>)}</ul></>
            )}
            {a.citations.length > 0 && (
              <details><summary>Policy excerpts used ({a.citations.length})</summary>
                {a.citations.map((c) => <p key={c.id}><strong>{c.id}</strong> <span className="muted">{c.policyTitle}</span><br />{c.excerpt}</p>)}
              </details>
            )}
            <p className="muted small">
              Guardrails: {a.guardrails.passed ? "passed" : `flagged (${a.guardrails.flags.join(", ")})`}
              {a.guardrails.fallbackUsed && ", safe template used"}. Model: {a.model.provider} / {a.model.name}.
              Steps: {a.trace.map((t) => `${t.node} ${t.ms}ms`).join(", ")}.
            </p>
          </>
        )}
      </section>

      {req.decisionType && (
        <section className="card">
          <h2>Decision</h2>
          <p><strong>{req.decisionType.replace("_", " ")}</strong> by {req.decidedBy}, {req.decidedAt && new Date(req.decidedAt).toLocaleString()}</p>
          {req.decisionReason && <p>{req.decisionReason}</p>}
        </section>
      )}

      {canDecide && (
        <section className="card stack">
          <h2>Your decision</h2>
          <p className="muted small">The AI suggestion is advice. Review the criteria and the notes, then decide. A reason is required to deny or request information.</p>
          <label>Reason<textarea rows={3} value={reason} onChange={(e) => setReason(e.target.value)} maxLength={2000} /></label>
          <div className="row">
            <button onClick={() => decide("APPROVE")} disabled={busy}>Approve</button>
            <button className="secondary" onClick={() => decide("REQUEST_INFO")} disabled={busy || !reason.trim()}>Request information</button>
            <button className="danger" onClick={() => decide("DENY")} disabled={busy || !reason.trim()}>Deny</button>
          </div>
        </section>
      )}

      <section className="card">
        <h2>Audit trail</h2>
        <ul className="audit">
          {audit.map((e) => (
            <li key={e.id}><span className="muted">{new Date(e.createdAt).toLocaleString()}</span> <strong>{e.actor}</strong> {e.action}{e.detail && <span className="muted"> ({e.detail})</span>}</li>
          ))}
        </ul>
      </section>
    </>
  );
}

export default function RequestDetail() {
  const { id = "" } = useParams<{ id: string }>();
  return <Shell>{(s) => <Detail id={id} session={s} />}</Shell>;
}
