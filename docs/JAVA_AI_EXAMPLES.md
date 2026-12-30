# Java AI examples: LangChain4j and Spring AI

**Status: written, not yet compiled or run.** Run `mvn test` in each folder. If a dependency version does not resolve or an API has moved, use the latest version from search.maven.org, fix the compile error, and update the README status row. Claim these in an interview only after the tests pass on your machine.

## What they are
Two small, standalone Maven modules (Java 21) that do the one job where a model is allowed to help: **write the reviewer-facing explanation** for a result the rules engine already decided. Each module has the same shape:

```
CriterionResult   record: id, text, status (MET / NOT_MET / UNKNOWN), reason
Explainer         calls the model, validates the draft, falls back to a template
DraftGuard        plain Java checks, no framework: EMPTY, DENIAL_LANGUAGE, UNKNOWN_REFERENCE, PII_DETECTED
```

The recommendation is an input, never an output. A draft that denies, cites a criterion id that does not exist, leaks an identifier, or is empty is replaced by a template. A model outage is caught and also produces the template (`MODEL_ERROR`).

## Why they are separate from the Python agent
The Python agent already does this inside LangGraph and is tested. The Java modules show the same pattern in the Java ecosystem, without re-platforming a working service. In an interview: *"The production path of the prototype uses Python for the agent. I also implemented the explain-and-validate step in Java with LangChain4j and Spring AI to compare the two."*

## LangChain4j module (`java-ai/langchain4j-explainer`)
- `ExplanationWriter` is an interface with `@SystemMessage` and `@UserMessage`; `AiServices.create(ExplanationWriter.class, chatModel)` generates the implementation. Template variables use `@V`.
- Tests use a scripted `ChatModel` (no network): good draft passes, denial language falls back, unknown criterion id falls back, PII falls back, model outage falls back.
- To use a real model, construct any LangChain4j `ChatModel` (OpenAI, Anthropic, Azure OpenAI, Ollama) and pass it to `new Explainer(model)`.

## Spring AI module (`java-ai/springai-explainer`)
- `ChatClient.builder(chatModel).defaultSystem(SYSTEM).build()`, then `client.prompt().user(...).call().content()`.
- Same five tests with a scripted Spring AI `ChatModel`.
- In a Spring Boot app the `ChatClient.Builder` is auto-configured from properties; the module builds it by hand so the tests need no Spring context.

## LangChain4j vs Spring AI, in one table
| | LangChain4j | Spring AI |
|---|---|---|
| Fits best | Any Java app, framework-agnostic | Spring Boot apps (auto-config, properties, actuator) |
| Typed AI calls | `AiServices` interface proxies | `ChatClient` fluent API, structured output converters |
| Models | Many providers | Many providers |
| Choose when | Not on Spring, or you want the interface-proxy style | Already on Spring Boot and want idiomatic config |

## Run
```bash
cd java-ai/langchain4j-explainer && mvn test
cd java-ai/springai-explainer    && mvn test
```
