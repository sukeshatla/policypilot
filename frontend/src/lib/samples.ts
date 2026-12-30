import type { NewRequest } from "./types";

// Synthetic examples only. Names, dates, phone numbers and ids are made up to exercise PII masking.
export const SAMPLES: { label: string; request: NewRequest }[] = [
  {
    label: "Lumbar MRI: documentation complete",
    request: {
      memberId: "MBR-100234", memberName: "Maria Lopez", dateOfBirth: "1971-03-14", sex: "F", cpt: "72148",
      icd10: ["M54.5"], serviceDescription: "MRI lumbar spine without contrast", urgency: "ROUTINE",
      clinicalNotes:
        "Maria Lopez, DOB 03/14/1971, phone 919-555-0142. Presents with low back pain radiating to the left leg for 3 months. " +
        "Treated with physical therapy for 8 weeks and naproxen with partial relief only. No prior lumbar MRI. " +
        "No fever, no bowel or bladder dysfunction.",
    },
  },
  {
    label: "Lumbar MRI: missing therapy history",
    request: {
      memberId: "MBR-100877", memberName: "James Carter", dateOfBirth: "1984-09-02", sex: "M", cpt: "72148",
      icd10: ["M54.5"], serviceDescription: "MRI lumbar spine without contrast", urgency: "ROUTINE",
      clinicalNotes:
        "James Carter reports low back pain for 3 weeks after lifting. Takes ibuprofen occasionally. Exam shows tenderness, no weakness.",
    },
  },
  {
    label: "Lumbar MRI: urgent red flag",
    request: {
      memberId: "MBR-100992", memberName: "Linda Park", dateOfBirth: "1966-11-21", sex: "F", cpt: "72148",
      icd10: ["M54.5"], serviceDescription: "MRI lumbar spine without contrast", urgency: "URGENT",
      clinicalNotes:
        "Linda Park, seen today. Low back pain with new saddle anesthesia and urinary retention since yesterday. Concern for cauda equina syndrome.",
    },
  },
  {
    label: "Knee replacement: BMI above limit",
    request: {
      memberId: "MBR-200311", memberName: "Robert Shaw", dateOfBirth: "1958-05-30", sex: "M", cpt: "27447",
      icd10: ["M17.11"], serviceDescription: "Total knee arthroplasty, right", urgency: "ROUTINE",
      clinicalNotes:
        "Robert Shaw has severe right knee osteoarthritis, Kellgren-Lawrence grade 4. Completed 16 weeks of physical therapy and NSAIDs plus a steroid injection. " +
        "Pain limits walking and stairs. BMI 42. No active infection.",
    },
  },
];
