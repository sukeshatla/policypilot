"""API contracts (camelCase so the Java backend and the frontend share the same field names)."""
from typing import Literal, Optional

from pydantic import BaseModel, Field

Recommendation = Literal["APPROVE_RECOMMENDED", "NEEDS_CLINICAL_REVIEW", "INFO_NEEDED"]
CriterionStatus = Literal["MET", "NOT_MET", "UNKNOWN"]


class Patient(BaseModel):
    ageYears: Optional[int] = None
    sex: Optional[str] = None


class AnalyzeRequest(BaseModel):
    requestId: str
    cpt: str
    icd10: list[str] = Field(default_factory=list)
    serviceDescription: str = ""
    urgency: Literal["ROUTINE", "URGENT"] = "ROUTINE"
    patient: Patient = Field(default_factory=Patient)
    clinicalNotes: str = Field(max_length=20000)


class CriterionResult(BaseModel):
    id: str
    text: str
    status: CriterionStatus
    evidence: Optional[str] = None
    reason: str
    citations: list[str] = Field(default_factory=list)


class Citation(BaseModel):
    id: str
    policyId: str
    policyTitle: str
    section: str
    excerpt: str


class GuardrailReport(BaseModel):
    passed: bool
    flags: list[str]
    attempts: int
    fallbackUsed: bool


class ModelInfo(BaseModel):
    provider: str
    name: str


class TraceStep(BaseModel):
    node: str
    ms: float


class AnalyzeResponse(BaseModel):
    requestId: str
    recommendation: Recommendation
    expedite: bool
    summary: str
    rationale: str
    evidenceScore: float
    criteria: list[CriterionResult]
    missingInformation: list[str]
    citations: list[Citation]
    guardrails: GuardrailReport
    model: ModelInfo
    trace: list[TraceStep]


class Draft(BaseModel):
    """What the drafting step must return. The recommendation is checked against the rule engine."""
    recommendation: Recommendation
    summary: str = Field(min_length=10, max_length=1200)
    rationale: str = Field(min_length=10, max_length=4000)


class Facts(BaseModel):
    """Structured facts pulled out of the clinical notes."""
    low_back_pain: bool = False
    therapy_weeks: Optional[float] = None
    therapies: list[str] = Field(default_factory=list)
    red_flags: list[str] = Field(default_factory=list)
    prior_mri_12mo: Optional[bool] = None
    new_or_worsening_neuro: bool = False
    kl_grade: Optional[int] = Field(default=None, ge=0, le=4)
    bmi: Optional[float] = Field(default=None, ge=10, le=100)
    functional_limitation: bool = False
    active_infection: Optional[bool] = None
    epworth: Optional[int] = Field(default=None, ge=0, le=24)
    sleep_symptoms: list[str] = Field(default_factory=list)
    comorbidities: list[str] = Field(default_factory=list)
    cardiopulm_neuromuscular: list[str] = Field(default_factory=list)
    hsat_inconclusive: bool = False
