package com.pixsion.priorauth.core;

import java.util.Set;

/**
 * The request lifecycle. Kept free of Spring so it is trivial to test.
 *
 * <pre>
 * SUBMITTED --analyze--> ANALYZED --decision--> APPROVED | DENIED | INFO_REQUESTED
 *                           ^                                         |
 *                           +------------ analyze again <-------------+  (after the requester adds information)
 * </pre>
 * The AI never moves a request to APPROVED or DENIED. Only a reviewer's decision does, and only after an analysis exists.
 */
public final class WorkflowRules {

    public enum Status { SUBMITTED, ANALYZED, APPROVED, DENIED, INFO_REQUESTED }

    public enum DecisionType {
        APPROVE(Status.APPROVED, false), DENY(Status.DENIED, true), REQUEST_INFO(Status.INFO_REQUESTED, true);

        public final Status resulting;
        public final boolean reasonRequired;

        DecisionType(Status resulting, boolean reasonRequired) {
            this.resulting = resulting;
            this.reasonRequired = reasonRequired;
        }
    }

    private static final Set<Status> CAN_ANALYZE = Set.of(Status.SUBMITTED, Status.ANALYZED, Status.INFO_REQUESTED);

    private WorkflowRules() {}

    public static boolean canAnalyze(Status s) {
        return CAN_ANALYZE.contains(s);
    }

    public static boolean canDecide(Status s) {
        return s == Status.ANALYZED;
    }

    /** Throws IllegalStateException with a message safe to show to the user. */
    public static Status decide(Status current, DecisionType type, String reason) {
        if (!canDecide(current)) {
            throw new IllegalStateException("A decision can only be recorded after the AI analysis has been reviewed (status is " + current + ")");
        }
        if (type.reasonRequired && (reason == null || reason.isBlank())) {
            throw new IllegalArgumentException("A reason is required for " + type);
        }
        return type.resulting;
    }
}
