package com.pixsion.policypilot.lc4j;

import dev.langchain4j.model.chat.ChatModel;
import dev.langchain4j.service.AiServices;
import java.util.List;
import java.util.Set;
import java.util.stream.Collectors;

/**
 * Writes the reviewer-facing explanation with LangChain4j, then validates it.
 * If the model's text fails a check, a deterministic template is used instead.
 * The recommendation itself always comes from the rules engine, never from the model.
 */
public class Explainer {
    private final ExplanationWriter writer;

    public Explainer(ChatModel model) {
        this.writer = AiServices.create(ExplanationWriter.class, model);
    }

    public record Result(String text, boolean fallbackUsed, List<String> flags) {}

    public Result explain(String recommendation, List<CriterionResult> criteria) {
        String block = criteria.stream()
                .map(c -> "- %s %s: %s".formatted(c.id(), c.status(), c.reason()))
                .collect(Collectors.joining("\n"));
        Set<String> ids = criteria.stream().map(CriterionResult::id).collect(Collectors.toSet());
        try {
            String draft = writer.explain(recommendation, block);
            List<String> flags = DraftGuard.check(draft, ids);
            if (flags.isEmpty()) return new Result(draft.trim(), false, flags);
            return new Result(template(recommendation, criteria), true, flags);
        } catch (RuntimeException e) {
            return new Result(template(recommendation, criteria), true, List.of("MODEL_ERROR"));
        }
    }

    static String template(String recommendation, List<CriterionResult> criteria) {
        long met = criteria.stream().filter(c -> "MET".equals(c.status())).count();
        return "%d of %d policy criteria met. Recommendation: %s. A reviewer makes the final decision."
                .formatted(met, criteria.size(), recommendation);
    }
}
