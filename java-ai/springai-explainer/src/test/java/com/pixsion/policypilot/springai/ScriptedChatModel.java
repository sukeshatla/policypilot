package com.pixsion.policypilot.springai;

import java.util.ArrayList;
import java.util.List;
import org.springframework.ai.chat.messages.AssistantMessage;
import org.springframework.ai.chat.model.ChatModel;
import org.springframework.ai.chat.model.ChatResponse;
import org.springframework.ai.chat.model.Generation;
import org.springframework.ai.chat.prompt.Prompt;

/** A fake model for tests: returns a scripted reply, or throws. No network, no API key. */
class ScriptedChatModel implements ChatModel {
    private final String reply;
    private final boolean fail;
    final List<Prompt> prompts = new ArrayList<>();

    ScriptedChatModel(String reply, boolean fail) { this.reply = reply; this.fail = fail; }

    @Override
    public ChatResponse call(Prompt prompt) {
        prompts.add(prompt);
        if (fail) throw new RuntimeException("model down");
        return new ChatResponse(List.of(new Generation(new AssistantMessage(reply))));
    }
}
