import type { Recommendation, Status } from "@/lib/types";

const STATUS_LABEL: Record<Status, string> = {
  SUBMITTED: "Submitted", ANALYZED: "Awaiting review", APPROVED: "Approved", DENIED: "Denied", INFO_REQUESTED: "Info requested",
};
const REC_LABEL: Record<Recommendation, string> = {
  APPROVE_RECOMMENDED: "AI suggests approval", NEEDS_CLINICAL_REVIEW: "AI: needs clinical review", INFO_NEEDED: "AI: more info needed",
};

export function StatusBadge({ status }: { status: Status }) {
  return <span className={`badge status-${status.toLowerCase()}`}>{STATUS_LABEL[status]}</span>;
}
export function RecommendationBadge({ rec }: { rec: Recommendation | null }) {
  if (!rec) return <span className="muted">Not analyzed</span>;
  return <span className={`badge rec-${rec.toLowerCase()}`}>{REC_LABEL[rec]}</span>;
}
