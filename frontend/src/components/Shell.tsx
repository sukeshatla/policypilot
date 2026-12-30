import { Link, useNavigate } from "react-router-dom";
import { useEffect, useState } from "react";
import { getSession, setSession } from "@/lib/api";
import type { Session } from "@/lib/types";

/** Page frame. Redirects to /login when there is no session. */
export default function Shell({ children }: { children: (s: Session) => React.ReactNode }) {
  const navigate = useNavigate();
  const [session, setLocal] = useState<Session | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const s = getSession();
    if (!s) navigate("/login", { replace: true });
    setLocal(s);
    setReady(true);
  }, [navigate]);

  if (!ready || !session) return <main className="page"><p className="muted">Loading...</p></main>;

  return (
    <>
      <header className="topbar">
        <Link to="/" className="brand">PolicyPilot</Link>
        <nav>
          {session.role === "REQUESTER" && <Link to="/new">New request</Link>}
          <span className="muted">{session.username} ({session.role.toLowerCase()})</span>
          <button className="link" onClick={() => { setSession(null); navigate("/login", { replace: true }); }}>Sign out</button>
        </nav>
      </header>
      <main className="page">
        <p className="banner">Prototype: synthetic data only. Do not enter real patient or customer information.</p>
        {children(session)}
      </main>
    </>
  );
}
