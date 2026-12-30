package com.pixsion.policypilot.lc4j;

import dev.langchain4j.service.SystemMessage;
import dev.langchain4j.service.UserMessage;

/**
 * LangChain4j "AI Service": an interface that LangChain4j turns into a working client.
 * The prompt lives here, next to the method that uses it.
 */
public interface ExplanationWriter {

    @SystemMessage("""
        You help clinical and policy reviewers. Write a short, plain explanation of a policy pre-screen.
        Rules: use only the facts given. Do not change the recommendation. Never say a request is denied
        or rejected; a human reviewer decides. Cite criterion ids exactly as given. Do not repeat personal identifiers.
        """)
    @UserMessage("Recommendation: {{recommendation}}\nCriteria:\n{{criteria}}\nWrite the explanation.")
    String explain(@dev.langchain4j.service.V("recommendation") String recommendation,
                   @dev.langchain4j.service.V("criteria") String criteria);
}
