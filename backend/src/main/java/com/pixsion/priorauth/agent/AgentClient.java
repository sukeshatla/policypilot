package com.pixsion.priorauth.agent;

import com.fasterxml.jackson.databind.JsonNode;
import com.pixsion.priorauth.security.AppProperties;
import java.util.List;
import java.util.Map;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

/** The only class that talks to the Python agent. Short timeouts, API key header, no notes in logs or errors. */
@Component
public class AgentClient {

    public static class AgentUnavailableException extends RuntimeException {
        public AgentUnavailableException(String message, Throwable cause) { super(message, cause); }
    }

    private final RestClient http;

    public AgentClient(AppProperties props) {
        var factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(props.agent().connectTimeoutMs());
        factory.setReadTimeout(props.agent().readTimeoutMs());
        this.http = RestClient.builder().baseUrl(props.agent().baseUrl()).requestFactory(factory)
                .defaultHeader("X-API-Key", props.agent().apiKey()).build();
    }

    /** Request body already contains only masked notes plus age and sex. */
    public JsonNode analyze(String requestId, String cpt, List<String> icd10, String serviceDescription,
                            String urgency, Integer ageYears, String sex, String maskedNotes) {
        Map<String, Object> body = Map.of(
                "requestId", requestId, "cpt", cpt, "icd10", icd10, "serviceDescription", serviceDescription,
                "urgency", urgency, "patient", patient(ageYears, sex), "clinicalNotes", maskedNotes);
        try {
            return http.post().uri("/v1/analyze").body(body).retrieve().body(JsonNode.class);
        } catch (Exception e) {
            // Deliberately do not include the exception message: it can echo the request body.
            throw new AgentUnavailableException("The analysis service is unavailable", e);
        }
    }

    private static Map<String, Object> patient(Integer age, String sex) {
        var m = new java.util.HashMap<String, Object>();
        if (age != null) m.put("ageYears", age);
        if (sex != null) m.put("sex", sex);
        return m;
    }
}
