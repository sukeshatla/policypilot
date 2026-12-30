import { useNavigate } from "react-router-dom";
import { useState } from "react";
import Shell from "@/components/Shell";
import { ApiError, api } from "@/lib/api";
import { SAMPLES } from "@/lib/samples";
import type { NewRequest } from "@/lib/types";

const EMPTY: NewRequest = {
  memberId: "", memberName: "", dateOfBirth: "", sex: "F", cpt: "72148", icd10: ["M54.5"],
  serviceDescription: "", urgency: "ROUTINE", clinicalNotes: "",
};

function Form() {
  const navigate = useNavigate();
  const [form, setForm] = useState<NewRequest>(EMPTY);
  const [icd, setIcd] = useState("M54.5");
  const [error, setError] = useState<string | null>(null);
  const [fields, setFields] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);

  const set = <K extends keyof NewRequest>(k: K, v: NewRequest[K]) => setForm((f) => ({ ...f, [k]: v }));

  function loadSample(i: number) {
    if (i < 0) return;
    const s = SAMPLES[i].request;
    setForm(s);
    setIcd(s.icd10.join(", "));
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true); setError(null); setFields({});
    try {
      const icd10 = icd.split(",").map((c) => c.trim().toUpperCase()).filter(Boolean);
      const created = await api.create({ ...form, icd10 });
      navigate(`/requests/${created.id}`);
    } catch (err) {
      if (err instanceof ApiError) { setError(err.message); setFields(err.fields ?? {}); }
      else setError("Could not submit the request");
    } finally {
      setBusy(false);
    }
  }

  const fe = (name: string) => (fields[name] ? <span className="error small">{fields[name]}</span> : null);

  return (
    <>
      <h1>New review request</h1>
      <label className="inline">Load a synthetic example
        <select defaultValue={-1} onChange={(e) => loadSample(Number(e.target.value))}>
          <option value={-1}>Choose...</option>
          {SAMPLES.map((s, i) => <option key={s.label} value={i}>{s.label}</option>)}
        </select>
      </label>
      <form onSubmit={submit} className="card stack">
        <div className="grid">
          <label>Member ID<input value={form.memberId} onChange={(e) => set("memberId", e.target.value)} required />{fe("memberId")}</label>
          <label>Member name<input value={form.memberName} onChange={(e) => set("memberName", e.target.value)} required />{fe("memberName")}</label>
          <label>Date of birth<input type="date" value={form.dateOfBirth} onChange={(e) => set("dateOfBirth", e.target.value)} required />{fe("dateOfBirth")}</label>
          <label>Sex
            <select value={form.sex} onChange={(e) => set("sex", e.target.value)}>
              <option value="F">Female</option><option value="M">Male</option><option value="X">Other</option>
            </select>
          </label>
          <label>CPT code<input value={form.cpt} onChange={(e) => set("cpt", e.target.value)} inputMode="numeric" maxLength={5} required />{fe("cpt")}</label>
          <label>ICD-10 codes (comma separated)<input value={icd} onChange={(e) => setIcd(e.target.value)} required />{Object.keys(fields).filter((k) => k.startsWith("icd10")).map((k) => <span key={k} className="error small">{fields[k]}</span>)}</label>
          <label className="wide">Requested service<input value={form.serviceDescription} onChange={(e) => set("serviceDescription", e.target.value)} required />{fe("serviceDescription")}</label>
          <label>Urgency
            <select value={form.urgency} onChange={(e) => set("urgency", e.target.value)}>
              <option value="ROUTINE">Routine</option><option value="URGENT">Urgent</option>
            </select>
          </label>
        </div>
        <label>Clinical notes
          <textarea rows={9} value={form.clinicalNotes} onChange={(e) => set("clinicalNotes", e.target.value)} maxLength={20000} required />
          {fe("clinicalNotes")}
        </label>
        <p className="muted small">The analysis service never receives the member name, id or date of birth. Notes are masked first, and only age and sex are sent.</p>
        {error && <p className="error" role="alert">{error}</p>}
        <button disabled={busy}>{busy ? "Submitting..." : "Submit request"}</button>
      </form>
    </>
  );
}

export default function NewRequest() {
  return <Shell>{() => <Form />}</Shell>;
}
