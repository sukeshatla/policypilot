export type Role = "REQUESTER" | "REVIEWER";
export type Status = "SUBMITTED" | "ANALYZED" | "APPROVED" | "DENIED" | "INFO_REQUESTED";
export type Recommendation = "APPROVE_RECOMMENDED" | "NEEDS_CLINICAL_REVIEW" | "INFO_NEEDED";
export type DecisionType = "APPROVE" | "DENY" | "REQUEST_INFO";

export interface Session { token: string; username: string; role: Role }

export interface Criterion {
  id: string; text: string; status: "MET" | "NOT_MET" | "UNKNOWN";
  evidence?: string | null; reason: string; citations: string[];
}
export interface Citation { id: string; policyId: string; policyTitle: string; section: string; excerpt: string }
export interface Analysis {
  recommendation: Recommendation; expedite: boolean; summary: string; rationale: string; evidenceScore: number;
  criteria: Criterion[]; missingInformation: string[]; citations: Citation[];
  guardrails: { passed: boolean; flags: string[]; attempts: number; fallbackUsed: boolean };
  model: { provider: string; name: string };
  trace: { node: string; ms: number }[];
}

export interface RequestSummary {
  id: string; memberName: string; cpt: string; serviceDescription: string; urgency: string;
  status: Status; recommendation: Recommendation | null; createdAt: string;
}
export interface RequestView {
  id: string; memberId: string; memberName: string; dateOfBirth: string; sex: string | null; cpt: string;
  icd10: string[]; serviceDescription: string; urgency: string; clinicalNotes: string; status: Status;
  recommendation: Recommendation | null; analysis: Analysis | null; createdBy: string; createdAt: string;
  decisionType: DecisionType | null; decisionReason: string | null; decidedBy: string | null; decidedAt: string | null;
}
export interface AuditEntry { id: number; actor: string; action: string; detail: string | null; createdAt: string }

export interface NewRequest {
  memberId: string; memberName: string; dateOfBirth: string; sex: string; cpt: string; icd10: string[];
  serviceDescription: string; urgency: string; clinicalNotes: string;
}
