package com.pixsion.policypilot.lc4j;

import static org.junit.jupiter.api.Assertions.*;

import java.util.List;
import org.junit.jupiter.api.Test;

class ExplainerTest {
    private final List<CriterionResult> criteria = List.of(
            new CriterionResult("LSM-C1", "Qualifying diagnosis", "MET", "Back pain documented."),
            new CriterionResult("LSM-C2", "Conservative therapy", "UNKNOWN", "Duration not documented."));

    @Test void goodDraftIsUsed() {
        var model = new ScriptedChatModel("LSM-C1 is met. LSM-C2 cannot be assessed because the therapy duration is missing.", false);
        var result = new Explainer(model).explain("INFO_NEEDED", criteria);
        assertFalse(result.fallbackUsed());
        assertTrue(result.text().contains("LSM-C2"));
        assertEquals(1, model.requests.size()); // the prompt reached the model through the AI service
    }

    @Test void denialLanguageFallsBackToTemplate() {
        var result = new Explainer(new ScriptedChatModel("This request is denied.", false)).explain("INFO_NEEDED", criteria);
        assertTrue(result.fallbackUsed());
        assertTrue(result.flags().contains("DENIAL_LANGUAGE"));
        assertFalse(result.text().toLowerCase().contains("denied"));
    }

    @Test void unknownCriterionIdIsRejected() {
        var result = new Explainer(new ScriptedChatModel("LSM-C9 fails.", false)).explain("INFO_NEEDED", criteria);
        assertTrue(result.fallbackUsed());
        assertTrue(result.flags().contains("UNKNOWN_REFERENCE"));
    }

    @Test void leakedIdentifierIsRejected() {
        var result = new Explainer(new ScriptedChatModel("Member MBR-100234 qualifies for LSM-C1.", false)).explain("INFO_NEEDED", criteria);
        assertTrue(result.fallbackUsed());
        assertTrue(result.flags().contains("PII_DETECTED"));
    }

    @Test void modelOutageFallsBack() {
        var result = new Explainer(new ScriptedChatModel("", true)).explain("INFO_NEEDED", criteria);
        assertTrue(result.fallbackUsed());
        assertEquals(List.of("MODEL_ERROR"), result.flags());
        assertTrue(result.text().startsWith("1 of 2"));
    }
}
