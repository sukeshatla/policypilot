package com.pixsion.priorauth.domain;

import com.pixsion.priorauth.core.WorkflowRules.DecisionType;
import com.pixsion.priorauth.core.WorkflowRules.Status;
import jakarta.persistence.*;
import java.time.Instant;
import java.time.LocalDate;
import java.util.UUID;

@Entity
@Table(name = "prior_auth_request")
public class PriorAuthRequest {
    @Id private UUID id;
    @Column(name = "member_id", nullable = false) private String memberId;
    @Column(name = "member_name", nullable = false) private String memberName;
    @Column(name = "date_of_birth", nullable = false) private LocalDate dateOfBirth;
    private String sex;
    @Column(nullable = false) private String cpt;
    @Column(nullable = false) private String icd10;
    @Column(name = "service_description", nullable = false) private String serviceDescription;
    @Column(nullable = false) private String urgency;
    @Column(name = "clinical_notes", nullable = false, columnDefinition = "TEXT") private String clinicalNotes;
    @Enumerated(EnumType.STRING) @Column(nullable = false) private Status status;
    private String recommendation;
    @Column(name = "analysis_json", columnDefinition = "TEXT") private String analysisJson;
    @Column(name = "created_by", nullable = false) private String createdBy;
    @Column(name = "created_at", nullable = false) private Instant createdAt;
    @Enumerated(EnumType.STRING) @Column(name = "decision_type") private DecisionType decisionType;
    @Column(name = "decision_reason") private String decisionReason;
    @Column(name = "decided_by") private String decidedBy;
    @Column(name = "decided_at") private Instant decidedAt;

    protected PriorAuthRequest() {}

    public PriorAuthRequest(String memberId, String memberName, LocalDate dob, String sex, String cpt, String icd10,
                            String serviceDescription, String urgency, String clinicalNotes, String createdBy) {
        this.id = UUID.randomUUID();
        this.memberId = memberId; this.memberName = memberName; this.dateOfBirth = dob; this.sex = sex;
        this.cpt = cpt; this.icd10 = icd10; this.serviceDescription = serviceDescription; this.urgency = urgency;
        this.clinicalNotes = clinicalNotes; this.createdBy = createdBy;
        this.status = Status.SUBMITTED; this.createdAt = Instant.now();
    }

    public void recordAnalysis(String recommendation, String analysisJson) {
        this.recommendation = recommendation; this.analysisJson = analysisJson; this.status = Status.ANALYZED;
    }

    public void recordDecision(DecisionType type, Status newStatus, String reason, String reviewer) {
        this.decisionType = type; this.status = newStatus; this.decisionReason = reason;
        this.decidedBy = reviewer; this.decidedAt = Instant.now();
    }

    public UUID getId() { return id; }
    public String getMemberId() { return memberId; }
    public String getMemberName() { return memberName; }
    public LocalDate getDateOfBirth() { return dateOfBirth; }
    public String getSex() { return sex; }
    public String getCpt() { return cpt; }
    public String getIcd10() { return icd10; }
    public String getServiceDescription() { return serviceDescription; }
    public String getUrgency() { return urgency; }
    public String getClinicalNotes() { return clinicalNotes; }
    public Status getStatus() { return status; }
    public String getRecommendation() { return recommendation; }
    public String getAnalysisJson() { return analysisJson; }
    public String getCreatedBy() { return createdBy; }
    public Instant getCreatedAt() { return createdAt; }
    public DecisionType getDecisionType() { return decisionType; }
    public String getDecisionReason() { return decisionReason; }
    public String getDecidedBy() { return decidedBy; }
    public Instant getDecidedAt() { return decidedAt; }
}
