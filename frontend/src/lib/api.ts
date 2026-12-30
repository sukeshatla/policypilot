import type { AuditEntry, DecisionType, NewRequest, RequestSummary, RequestView, Session } from "./types";

const KEY = "priorauth.session";

export function getSession(): Session | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.sessionStorage.getItem(KEY);
    return raw ? (JSON.parse(raw) as Session) : null;
  } catch {
    return null;
  }
}
export function setSession(s: Session | null) {
  if (s) window.sessionStorage.setItem(KEY, JSON.stringify(s));
  else window.sessionStorage.removeItem(KEY);
}

export class ApiError extends Error {
  constructor(public status: number, message: string, public fields?: Record<string, string>) {
    super(message);
  }
}

async function call<T>(path: string, init: RequestInit = {}): Promise<T> {
  const session = getSession();
  const res = await fetch(`/api${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(session ? { Authorization: `Bearer ${session.token}` } : {}),
      ...init.headers,
    },
  });
  if (res.status === 401 && session) {
    setSession(null);
    if (typeof window !== "undefined") window.location.href = "/login";
  }
  if (!res.ok) {
    let body: { message?: string; fields?: Record<string, string> } = {};
    try { body = await res.json(); } catch { /* empty body */ }
    throw new ApiError(res.status, body.message || `Request failed (${res.status})`, body.fields);
  }
  return (await res.json()) as T;
}

export const api = {
  login: (username: string, password: string) =>
    call<Session & { expiresInSeconds: number }>("/auth/login", { method: "POST", body: JSON.stringify({ username, password }) }),
  list: () => call<RequestSummary[]>("/requests"),
  get: (id: string) => call<RequestView>(`/requests/${id}`),
  create: (r: NewRequest) => call<RequestView>("/requests", { method: "POST", body: JSON.stringify(r) }),
  analyze: (id: string) => call<RequestView>(`/requests/${id}/analyze`, { method: "POST" }),
  decide: (id: string, decision: DecisionType, reason: string) =>
    call<RequestView>(`/requests/${id}/decision`, { method: "POST", body: JSON.stringify({ decision, reason }) }),
  audit: (id: string) => call<AuditEntry[]>(`/requests/${id}/audit`),
};
