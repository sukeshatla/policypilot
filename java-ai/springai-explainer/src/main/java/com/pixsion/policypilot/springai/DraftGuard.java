package com.pixsion.policypilot.springai;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.regex.Pattern;

/** Same idea as the Python agent's guardrails, in plain Java: never trust model text without checking it. */
public final class DraftGuard {
    private static final Pattern DENIAL = Pattern.compile("\\b(deny|denies|denied|denial|reject|rejected|rejection|declined?)\\b", Pattern.CASE_INSENSITIVE);
    private static final Pattern REF = Pattern.compile("\\b[A-Z]{2,4}-C\\d+\\b");
    private static final Pattern PII = Pattern.compile("\\b\\d{3}-\\d{2}-\\d{4}\\b|\\b\\d{1,2}/\\d{1,2}/\\d{2,4}\\b|\\bMBR-\\d+\\b|[\\w.+-]+@[\\w-]+\\.[\\w.-]+");

    private DraftGuard() {}

    /** Returns the list of failed checks. Empty means the draft is safe to show. */
    public static List<String> check(String draft, Set<String> allowedCriterionIds) {
        List<String> flags = new ArrayList<>();
        if (draft == null || draft.isBlank()) { flags.add("EMPTY"); return flags; }
        if (DENIAL.matcher(draft).find()) flags.add("DENIAL_LANGUAGE");
        var m = REF.matcher(draft);
        while (m.find()) if (!allowedCriterionIds.contains(m.group())) { flags.add("UNKNOWN_REFERENCE"); break; }
        if (PII.matcher(draft).find()) flags.add("PII_DETECTED");
        return flags;
    }
}
