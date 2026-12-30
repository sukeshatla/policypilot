package com.pixsion.priorauth.core;

import static com.pixsion.priorauth.core.WorkflowRules.DecisionType.*;
import static com.pixsion.priorauth.core.WorkflowRules.Status.*;
import static org.junit.jupiter.api.Assertions.*;

import org.junit.jupiter.api.Test;

class WorkflowRulesTest {
    @Test void analyzeAllowedUntilDecided() {
        assertTrue(WorkflowRules.canAnalyze(SUBMITTED));
        assertTrue(WorkflowRules.canAnalyze(ANALYZED));
        assertTrue(WorkflowRules.canAnalyze(INFO_REQUESTED));
        assertFalse(WorkflowRules.canAnalyze(APPROVED));
        assertFalse(WorkflowRules.canAnalyze(DENIED));
    }

    @Test void decisionRequiresAnalysisFirst() {
        assertThrows(IllegalStateException.class, () -> WorkflowRules.decide(SUBMITTED, APPROVE, null));
        assertThrows(IllegalStateException.class, () -> WorkflowRules.decide(APPROVED, DENY, "x"));
    }

    @Test void decisionsMapToStatuses() {
        assertEquals(APPROVED, WorkflowRules.decide(ANALYZED, APPROVE, null));
        assertEquals(DENIED, WorkflowRules.decide(ANALYZED, DENY, "Does not meet policy"));
        assertEquals(INFO_REQUESTED, WorkflowRules.decide(ANALYZED, REQUEST_INFO, "Need therapy notes"));
    }

    @Test void denyAndRequestInfoNeedAReason() {
        assertThrows(IllegalArgumentException.class, () -> WorkflowRules.decide(ANALYZED, DENY, " "));
        assertThrows(IllegalArgumentException.class, () -> WorkflowRules.decide(ANALYZED, REQUEST_INFO, null));
    }
}
