package com.pixsion.priorauth.service;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.pixsion.priorauth.agent.AgentClient;
import com.pixsion.priorauth.core.PiiMasker;
import com.pixsion.priorauth.core.WorkflowRules;
import com.pixsion.priorauth.core.WorkflowRules.DecisionType;
import com.pixsion.priorauth.core.WorkflowRules.Status;
import com.pixsion.priorauth.domain.AuditEvent;
import com.pixsion.priorauth.domain.PriorAuthRequest;
import com.pixsion.priorauth.repo.AuditEventRepository;
import com.pixsion.priorauth.repo.PriorAuthRequestRepository;
import com.pixsion.priorauth.web.Dtos.*;
import java.time.LocalDate;
import java.time.Period;
import java.util.Arrays;
import java.util.List;
import java.util.UUID;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionTemplate;

@Service
public class RequestService {
    private final PriorAuthRequestRepository requests;
    private final AuditEventRepository audit;
    private final AgentClient agent;
    private final ObjectMapper mapper;
    private final TransactionTemplate tx;

    public RequestService(PriorAuthRequestRepository requests, AuditEventRepository audit, AgentClient agent,
                          ObjectMapper mapper, TransactionTemplate tx) {
        this.requests = requests; this.audit = audit; this.agent = agent; this.mapper = mapper; this.tx = tx;
    }

    public static class NotFoundException extends RuntimeException {
        public NotFoundException() { super("Request not found"); }
    }

    @Transactional
    public RequestView create(CreateRequest in, String actor) {
        var entity = new PriorAuthRequest(in.memberId().trim(), in.memberName().trim(), in.dateOfBirth(), in.sex(), in.cpt(),
                String.join(",", in.icd10()), in.serviceDescription().trim(), in.urgency(), in.clinicalNotes(), actor);
        requests.save(entity);
        audit.save(new AuditEvent(entity.getId(), actor, "SUBMITTED", "cpt=" + in.cpt() + " urgency=" + in.urgency()));
        return view(entity);
    }

    @Transactional(readOnly = true)
    public List<RequestSummary> list(String actor, boolean reviewer) {
        var rows = reviewer ? requests.findAllByOrderByCreatedAtDesc() : requests.findByCreatedByOrderByCreatedAtDesc(actor);
        return rows.stream().map(r -> new RequestSummary(r.getId(), r.getMemberName(), r.getCpt(), r.getServiceDescription(),
                r.getUrgency(), r.getStatus().name(), r.getRecommendation(), r.getCreatedAt())).toList();
    }

    @Transactional(readOnly = true)
    public RequestView get(UUID id, String actor, boolean reviewer) {
        return view(load(id, actor, reviewer));
    }

    /**
     * Not transactional on purpose: the slow call to the agent must not hold a database transaction open.
     * The agent receives masked notes plus age and sex only, never name, member id or date of birth.
     */
    public RequestView analyze(UUID id, String actor, boolean reviewer) {
        PriorAuthRequest r = load(id, actor, reviewer);
        if (!WorkflowRules.canAnalyze(r.getStatus())) {
            throw new IllegalStateException("This request has already been decided (status " + r.getStatus() + ")");
        }
        String masked = PiiMasker.mask(r.getClinicalNotes(), r.getMemberName(), r.getMemberId());
        int age = Period.between(r.getDateOfBirth(), LocalDate.now()).getYears();
        JsonNode result;
        try {
            result = agent.analyze(r.getId().toString(), r.getCpt(), Arrays.asList(r.getIcd10().split(",")),
                    r.getServiceDescription(), r.getUrgency(), age, r.getSex(), masked);
        } catch (AgentClient.AgentUnavailableException e) {
            audit.save(new AuditEvent(id, actor, "ANALYSIS_FAILED", "agent unavailable"));
            throw e;
        }
        return tx.execute(status -> saveAnalysis(id, actor, result));
    }

    private RequestView saveAnalysis(UUID id, String actor, JsonNode result) {
        PriorAuthRequest r = requests.findById(id).orElseThrow(NotFoundException::new);
        try {
            r.recordAnalysis(result.path("recommendation").asText(), mapper.writeValueAsString(result));
        } catch (JsonProcessingException e) {
            throw new IllegalStateException("Could not store the analysis", e);
        }
        requests.save(r);
        boolean fallback = result.path("guardrails").path("fallbackUsed").asBoolean();
        audit.save(new AuditEvent(id, actor, "ANALYZED", "recommendation=" + r.getRecommendation()
                + " guardrailsPassed=" + result.path("guardrails").path("passed").asBoolean() + (fallback ? " fallback" : "")));
        return view(r);
    }

    @Transactional
    public RequestView decide(UUID id, DecisionType type, String reason, String reviewer) {
        PriorAuthRequest r = requests.findById(id).orElseThrow(NotFoundException::new);
        if (r.getCreatedBy().equals(reviewer)) {
            throw new AccessDeniedException("Reviewers cannot decide their own requests");
        }
        Status next = WorkflowRules.decide(r.getStatus(), type, reason);
        r.recordDecision(type, next, reason == null ? null : reason.trim(), reviewer);
        requests.save(r);
        audit.save(new AuditEvent(id, reviewer, "DECISION_" + type.name(),
                "aiRecommendation=" + r.getRecommendation() + " followed=" + followed(r.getRecommendation(), type)));
        return view(r);
    }

    @Transactional(readOnly = true)
    public List<AuditView> auditTrail(UUID id, String actor, boolean reviewer) {
        load(id, actor, reviewer);
        return audit.findByRequestIdOrderByIdAsc(id).stream()
                .map(a -> new AuditView(a.getId(), a.getActor(), a.getAction(), a.getDetail(), a.getCreatedAt())).toList();
    }

    /** Whether the human's call matched the AI's suggestion. Useful for reviewing automation bias later. */
    static boolean followed(String recommendation, DecisionType type) {
        return (type == DecisionType.APPROVE && "APPROVE_RECOMMENDED".equals(recommendation))
                || (type == DecisionType.REQUEST_INFO && "INFO_NEEDED".equals(recommendation))
                || (type == DecisionType.DENY && "NEEDS_CLINICAL_REVIEW".equals(recommendation));
    }

    private PriorAuthRequest load(UUID id, String actor, boolean reviewer) {
        PriorAuthRequest r = requests.findById(id).orElseThrow(NotFoundException::new);
        // Same 404 for "does not exist" and "not yours" so ids cannot be probed.
        if (!reviewer && !r.getCreatedBy().equals(actor)) throw new NotFoundException();
        return r;
    }

    private RequestView view(PriorAuthRequest r) {
        JsonNode analysis = null;
        if (r.getAnalysisJson() != null) {
            try { analysis = mapper.readTree(r.getAnalysisJson()); } catch (JsonProcessingException ignored) { }
        }
        return new RequestView(r.getId(), r.getMemberId(), r.getMemberName(), r.getDateOfBirth(), r.getSex(), r.getCpt(),
                Arrays.asList(r.getIcd10().split(",")), r.getServiceDescription(), r.getUrgency(), r.getClinicalNotes(),
                r.getStatus().name(), r.getRecommendation(), analysis, r.getCreatedBy(), r.getCreatedAt(),
                r.getDecisionType(), r.getDecisionReason(), r.getDecidedBy(), r.getDecidedAt());
    }
}
