package com.pixsion.priorauth.web;

import com.fasterxml.jackson.databind.JsonNode;
import com.pixsion.priorauth.core.WorkflowRules.DecisionType;
import jakarta.validation.constraints.*;
import java.time.Instant;
import java.time.LocalDate;
import java.util.List;
import java.util.UUID;

public final class Dtos {
    private Dtos() {}

    public record LoginRequest(@NotBlank String username, @NotBlank String password) {}
    public record LoginResponse(String token, String username, String role, long expiresInSeconds) {}

    public record CreateRequest(
            @NotBlank @Size(max = 40) String memberId,
            @NotBlank @Size(max = 120) String memberName,
            @NotNull @Past LocalDate dateOfBirth,
            @Pattern(regexp = "M|F|X", message = "sex must be M, F or X") String sex,
            @NotBlank @Pattern(regexp = "\\d{5}", message = "CPT must be 5 digits") String cpt,
            @NotEmpty @Size(max = 10) List<@Pattern(regexp = "[A-Z]\\d{2}(\\.\\w{1,4})?", message = "invalid ICD-10 code") String> icd10,
            @NotBlank @Size(max = 300) String serviceDescription,
            @NotNull @Pattern(regexp = "ROUTINE|URGENT") String urgency,
            @NotBlank @Size(max = 20000) String clinicalNotes) {}

    public record DecisionRequest(@NotNull DecisionType decision, @Size(max = 2000) String reason) {}

    public record RequestView(
            UUID id, String memberId, String memberName, LocalDate dateOfBirth, String sex, String cpt,
            List<String> icd10, String serviceDescription, String urgency, String clinicalNotes, String status,
            String recommendation, JsonNode analysis, String createdBy, Instant createdAt,
            DecisionType decisionType, String decisionReason, String decidedBy, Instant decidedAt) {}

    public record RequestSummary(UUID id, String memberName, String cpt, String serviceDescription, String urgency,
                                 String status, String recommendation, Instant createdAt) {}

    public record AuditView(Long id, String actor, String action, String detail, Instant createdAt) {}
}
