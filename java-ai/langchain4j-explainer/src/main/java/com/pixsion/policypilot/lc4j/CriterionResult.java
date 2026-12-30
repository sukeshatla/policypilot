package com.pixsion.policypilot.lc4j;

/** One policy criterion as produced by the PolicyPilot agent (status is MET, NOT_MET or UNKNOWN). */
public record CriterionResult(String id, String text, String status, String reason) {}
