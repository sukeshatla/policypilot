package com.pixsion.policypilot.springai;

import java.util.List;
import java.util.Set;
import java.util.stream.Collectors;
import org.springframework.ai.chat.client.ChatClient;
import org.springframework.ai.chat.model.ChatModel;

/**
 * Writes the reviewer-facing explanation with Spring AI's ChatClient, then validates it.
 * Same behaviour as the LangChain4j version, so the two can be compared side by side.
 * In a Spring Boot app, ChatClient.Builder is injected and the provider (Anthropic, OpenAI, Azure OpenAI)
 * is chosen by a starter dependency and properties; here the ChatModel is passed in so tests can fake it.
 */
public class Explainer {
    private static final String SYSTEM = """
        You help clinical and policy reviewers. Write a short, plain explanation of a policy pre-screen.
        Rules: use only the facts given. Do not change the recommendation. Never say a request is denied
        or rejected; a human reviewer decides. Cite criterion ids exactly as given. Do not repeat personal identifiers.
        """;

    private final ChatClient client;

    public Explainer(ChatModel model) {
        this.client = ChatClient.builder(model).defaultSystem(SYSTEM).build();
    }

    public record Result(String text, boolean fallbackUsed, List<String> flags) {}

    public Result explain(String recommendation, List<CriterionResult> criteria) {
        String block = criteria.stream()
                .map(c -> "- %s %s: %s".formatted(c.id(), c.status(), c.reason()))
                .collect(Collectors.joining("\n"));
        Set<String> ids = criteria.stream().map(CriterionResult::id).collect(Collectors.toSet());
        try {
            String draft = client.prompt()
                    .user("Recommendation: %s\nCriteria:\n%s\nWrite the explanation.".formatted(recommendation, block))
                    .call().content();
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
