package com.pixsion.priorauth.core;

import static org.junit.jupiter.api.Assertions.*;

import org.junit.jupiter.api.Test;

class PiiMaskerTest {
    @Test void masksStructuredIdentifiers() {
        String out = PiiMasker.mask("SSN 123-45-6789, call 919-555-0142 or (919) 555-0142, mail a.b@x.org, DOB 03/14/1971, seen 2025-01-09, MBR-100234.");
        assertEquals("SSN [SSN], call [PHONE] or [PHONE], mail [EMAIL], DOB [DATE], seen [DATE], [MEMBER_ID].", out);
        assertFalse(PiiMasker.containsPii(out));
    }

    @Test void masksEachWordOfKnownNamesCaseInsensitivelyEvenInsideHyphenatedNames() {
        String out = PiiMasker.mask("Maria Lopez reports pain. MARIA says Lopez-Garcia is her mother. Dr. Smith agrees.", "Maria Lopez");
        assertEquals("[NAME] [NAME] reports pain. [NAME] says [NAME]-Garcia is her mother. Dr. Smith agrees.", out);
    }

    @Test void doesNotMaskClinicalTermsOrNumbers() {
        String text = "Low back pain for 8 weeks. BMI 31. Physical therapy twice weekly. KL grade 4.";
        assertEquals(text, PiiMasker.mask(text, "Ann Lee"));
    }

    @Test void shortNameFragmentsAndTitlesAreIgnored() {
        assertEquals("Mr is a title.", PiiMasker.mask("Mr is a title.", "Mr J"));
    }

    @Test void handlesNullAndBlank() {
        assertEquals("", PiiMasker.mask(null));
        assertEquals("", PiiMasker.mask("   "));
    }
}
