package com.pixsion.priorauth.core;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.regex.Pattern;

/**
 * Removes direct identifiers from free text before it leaves the backend.
 * Regex masking is a safety net, not a guarantee: it cannot catch every name or address.
 * That is why the agent only receives age and sex, and why only synthetic data belongs in this prototype.
 */
public final class PiiMasker {

    private static final Pattern SSN = Pattern.compile("\\b\\d{3}-\\d{2}-\\d{4}\\b");
    private static final Pattern PHONE = Pattern.compile("(?<!\\d)\\(?\\d{3}\\)?[-. ]\\d{3}[-. ]\\d{4}(?!\\d)");
    private static final Pattern EMAIL = Pattern.compile("\\b[\\w.+-]+@[\\w-]+\\.[\\w.-]+\\b");
    private static final Pattern DATE = Pattern.compile("\\b\\d{1,2}/\\d{1,2}/\\d{2,4}\\b|\\b\\d{4}-\\d{2}-\\d{2}\\b");
    private static final Pattern MEMBER_ID = Pattern.compile("\\bMBR-\\d+\\b", Pattern.CASE_INSENSITIVE);
    private static final Set<String> NAME_STOPWORDS = Set.of("mr", "mrs", "ms", "dr", "jr", "sr", "the", "and");

    private PiiMasker() {}

    /** @param knownNames full names of people we know are in the text (the member); each word is masked separately */
    public static String mask(String text, String... knownNames) {
        if (text == null || text.isBlank()) return "";
        String out = text;
        out = SSN.matcher(out).replaceAll("[SSN]");
        out = EMAIL.matcher(out).replaceAll("[EMAIL]");
        out = PHONE.matcher(out).replaceAll("[PHONE]");
        out = DATE.matcher(out).replaceAll("[DATE]");
        out = MEMBER_ID.matcher(out).replaceAll("[MEMBER_ID]");
        for (String token : nameTokens(knownNames)) {
            out = Pattern.compile("\\b" + Pattern.quote(token) + "\\b", Pattern.CASE_INSENSITIVE)
                    .matcher(out).replaceAll("[NAME]");
        }
        return out;
    }

    /** True if the text still contains something that looks like a direct identifier. */
    public static boolean containsPii(String text) {
        if (text == null) return false;
        return SSN.matcher(text).find() || EMAIL.matcher(text).find() || PHONE.matcher(text).find()
                || DATE.matcher(text).find() || MEMBER_ID.matcher(text).find();
    }

    private static List<String> nameTokens(String... names) {
        List<String> tokens = new ArrayList<>();
        if (names == null) return tokens;
        for (String name : names) {
            if (name == null) continue;
            for (String part : name.trim().split("[\\s,]+")) {
                String clean = part.replaceAll("[^\\p{L}'-]", "");
                if (clean.length() >= 2 && !NAME_STOPWORDS.contains(clean.toLowerCase())) tokens.add(clean);
            }
        }
        return tokens;
    }
}
