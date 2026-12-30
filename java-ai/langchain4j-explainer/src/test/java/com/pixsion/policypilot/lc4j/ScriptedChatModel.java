package com.pixsion.policypilot.lc4j;

import dev.langchain4j.data.message.AiMessage;
import dev.langchain4j.model.chat.ChatModel;
import dev.langchain4j.model.chat.request.ChatRequest;
import dev.langchain4j.model.chat.response.ChatResponse;
import java.util.ArrayList;
import java.util.List;

/** A fake model for tests: returns scripted replies, or throws. No network, no API key. */
class ScriptedChatModel implements ChatModel {
    private final String reply;
    private final boolean fail;
    final List<ChatRequest> requests = new ArrayList<>();

    ScriptedChatModel(String reply, boolean fail) { this.reply = reply; this.fail = fail; }

    @Override
    public ChatResponse doChat(ChatRequest request) {
        requests.add(request);
        if (fail) throw new RuntimeException("model down");
        return ChatResponse.builder().aiMessage(AiMessage.from(reply)).build();
    }
}
