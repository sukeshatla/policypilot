import { Link } from "react-router-dom";
import { useEffect, useState } from "react";
import Shell from "@/components/Shell";
import { RecommendationBadge, StatusBadge } from "@/components/Badges";
import { api } from "@/lib/api";
import type { RequestSummary, Session } from "@/lib/types";

function List({ session }: { session: Session }) {
  const [rows, setRows] = useState<RequestSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.list().then(setRows).catch((e: Error) => setError(e.message));
  }, []);

  return (
    <>
      <h1>{session.role === "REVIEWER" ? "Review queue" : "My requests"}</h1>
      {error && <p className="error" role="alert">{error}</p>}
      {!rows && !error && <p className="muted">Loading...</p>}
      {rows && rows.length === 0 && <p className="muted">No requests yet.{session.role === "REQUESTER" && <> <Link to="/new">Create one</Link>.</>}</p>}
      {rows && rows.length > 0 && (
        <table>
          <thead><tr><th>Member</th><th>Service</th><th>Urgency</th><th>AI pre-screen</th><th>Status</th><th>Created</th></tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id}>
                <td><Link to={`/requests/${r.id}`}>{r.memberName}</Link></td>
                <td>{r.serviceDescription} <span className="muted">CPT {r.cpt}</span></td>
                <td>{r.urgency === "URGENT" ? <strong className="urgent">URGENT</strong> : "Routine"}</td>
                <td><RecommendationBadge rec={r.recommendation} /></td>
                <td><StatusBadge status={r.status} /></td>
                <td className="muted">{new Date(r.createdAt).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  );
}

export default function Home() {
  return <Shell>{(s) => <List session={s} />}</Shell>;
}
