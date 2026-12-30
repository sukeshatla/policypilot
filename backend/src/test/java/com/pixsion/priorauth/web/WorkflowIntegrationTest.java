package com.pixsion.priorauth.web;

import static org.hamcrest.Matchers.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.pixsion.priorauth.agent.AgentClient;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.http.MediaType;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;

/** Full stack on H2 with the agent mocked. Run with: mvn test */
@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class WorkflowIntegrationTest {
    @Autowired MockMvc mvc;
    @Autowired ObjectMapper mapper;
    @MockBean AgentClient agent;

    private String login(String user, String pw) throws Exception {
        String body = mvc.perform(post("/api/auth/login").contentType(MediaType.APPLICATION_JSON)
                .content("{\"username\":\"" + user + "\",\"password\":\"" + pw + "\"}"))
                .andExpect(status().isOk()).andReturn().getResponse().getContentAsString();
        return "Bearer " + mapper.readTree(body).get("token").asText();
    }

    private static final String NEW_REQUEST = """
        {"memberId":"MBR-100234","memberName":"Maria Lopez","dateOfBirth":"1971-03-14","sex":"F","cpt":"72148",
         "icd10":["M54.5"],"serviceDescription":"MRI lumbar spine","urgency":"ROUTINE",
         "clinicalNotes":"Maria Lopez, DOB 03/14/1971, phone 919-555-0142. Low back pain. Physical therapy for 8 weeks."}""";

    private JsonNode analysis() throws Exception {
        return mapper.readTree("""
            {"recommendation":"APPROVE_RECOMMENDED","summary":"ok summary text","rationale":"ok rationale text",
             "guardrails":{"passed":true,"flags":[],"attempts":1,"fallbackUsed":false}}""");
    }

    private String create(String token) throws Exception {
        String body = mvc.perform(post("/api/requests").header("Authorization", token)
                .contentType(MediaType.APPLICATION_JSON).content(NEW_REQUEST))
                .andExpect(status().isCreated()).andReturn().getResponse().getContentAsString();
        return mapper.readTree(body).get("id").asText();
    }

    @Test void requestsRequireAToken() throws Exception {
        mvc.perform(get("/api/requests")).andExpect(status().isUnauthorized());
        mvc.perform(get("/api/requests").header("Authorization", "Bearer garbage")).andExpect(status().isUnauthorized());
    }

    @Test void wrongPasswordIsRejected() throws Exception {
        mvc.perform(post("/api/auth/login").contentType(MediaType.APPLICATION_JSON)
                .content("{\"username\":\"reviewer\",\"password\":\"nope\"}")).andExpect(status().isUnauthorized());
    }

    @Test void fullHappyPathWithMaskedAgentCallAndAudit() throws Exception {
        when(agent.analyze(any(), any(), any(), any(), any(), any(), any(), any())).thenReturn(analysis());
        String requester = login("requester", "requester123"), reviewer = login("reviewer", "reviewer123");
        String id = create(requester);

        mvc.perform(post("/api/requests/" + id + "/analyze").header("Authorization", requester))
                .andExpect(status().isOk()).andExpect(jsonPath("$.status").value("ANALYZED"))
                .andExpect(jsonPath("$.analysis.recommendation").value("APPROVE_RECOMMENDED"));

        // The agent must never see the name, DOB or phone, and gets age and sex only.
        ArgumentCaptor<String> notes = ArgumentCaptor.forClass(String.class);
        verify(agent).analyze(eq(id), eq("72148"), any(), any(), any(), anyInt(), eq("F"), notes.capture());
        org.junit.jupiter.api.Assertions.assertFalse(notes.getValue().contains("Maria"));
        org.junit.jupiter.api.Assertions.assertFalse(notes.getValue().contains("919-555-0142"));
        org.junit.jupiter.api.Assertions.assertFalse(notes.getValue().contains("03/14/1971"));

        // A requester cannot decide.
        mvc.perform(post("/api/requests/" + id + "/decision").header("Authorization", requester)
                .contentType(MediaType.APPLICATION_JSON).content("{\"decision\":\"APPROVE\"}")).andExpect(status().isForbidden());

        mvc.perform(post("/api/requests/" + id + "/decision").header("Authorization", reviewer)
                .contentType(MediaType.APPLICATION_JSON).content("{\"decision\":\"APPROVE\"}"))
                .andExpect(status().isOk()).andExpect(jsonPath("$.status").value("APPROVED"))
                .andExpect(jsonPath("$.decidedBy").value("reviewer"));

        mvc.perform(get("/api/requests/" + id + "/audit").header("Authorization", reviewer))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[*].action", contains("SUBMITTED", "ANALYZED", "DECISION_APPROVE")))
                .andExpect(content().string(not(containsString("Maria"))));
    }

    @Test void cannotDecideBeforeAnalysis() throws Exception {
        String id = create(login("requester", "requester123"));
        mvc.perform(post("/api/requests/" + id + "/decision").header("Authorization", login("reviewer", "reviewer123"))
                .contentType(MediaType.APPLICATION_JSON).content("{\"decision\":\"APPROVE\"}")).andExpect(status().isConflict());
    }

    @Test void denyNeedsAReason() throws Exception {
        when(agent.analyze(any(), any(), any(), any(), any(), any(), any(), any())).thenReturn(analysis());
        String requester = login("requester", "requester123"), reviewer = login("reviewer", "reviewer123");
        String id = create(requester);
        mvc.perform(post("/api/requests/" + id + "/analyze").header("Authorization", requester)).andExpect(status().isOk());
        mvc.perform(post("/api/requests/" + id + "/decision").header("Authorization", reviewer)
                .contentType(MediaType.APPLICATION_JSON).content("{\"decision\":\"DENY\"}")).andExpect(status().isBadRequest());
    }

    @Test void otherRequestersCannotSeeARequest() throws Exception {
        String id = create(login("requester", "requester123"));
        mvc.perform(get("/api/requests/" + id).header("Authorization", login("requester2", "requester123")))
                .andExpect(status().isNotFound());
        mvc.perform(get("/api/requests/" + id).header("Authorization", login("reviewer", "reviewer123")))
                .andExpect(status().isOk());
    }

    @Test void agentOutageReturns502WithoutLeakingNotes() throws Exception {
        when(agent.analyze(any(), any(), any(), any(), any(), any(), any(), any()))
                .thenThrow(new AgentClient.AgentUnavailableException("down", new RuntimeException("Low back pain")));
        String requester = login("requester", "requester123");
        String id = create(requester);
        mvc.perform(post("/api/requests/" + id + "/analyze").header("Authorization", requester))
                .andExpect(status().isBadGateway()).andExpect(content().string(not(containsString("Low back"))));
    }

    @Test void validationErrorsAreFieldLevel() throws Exception {
        String bad = NEW_REQUEST.replace("\"72148\"", "\"7214\"");
        mvc.perform(post("/api/requests").header("Authorization", login("requester", "requester123"))
                .contentType(MediaType.APPLICATION_JSON).content(bad))
                .andExpect(status().isBadRequest()).andExpect(jsonPath("$.fields.cpt").exists());
    }
}
