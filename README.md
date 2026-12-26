# Healthcare AI: Patient Intake, PHI Redaction & Red-Flag Triage

Decision-support intake triage pipeline for clinics: masks PHI (emails, phones, SSNs) before external LLM calls, enforces deterministic emergency red-flag escalation (`chest pain`, `shortness of breath`, `stroke`, etc.), and outputs structured clinician handoff notes.

> **Disclaimer:** Clinical decision-support prototype only — not a medical device. All emergent flags require immediate clinician review.

```bash
pip install -e ".[dev]"
pytest -v
clinic-intake --input samples/intake_batch.json --dry-run
```


---

## Demo (Dry-Run Output)

**Command:**
```bash
PYTHONPATH=src python3 -m clinic_intake.cli --input samples/intake_batch.json --dry-run
```

**Captured Output (`output/triage_results.json`):**
```json
[
  {
    "patient_ref": "PT-1001",
    "phi_redactions": 2,
    "deterministic_red_flags": ["chest pain", "shortness of breath"],
    "acuity": "emergent",
    "requires_immediate_escalation": true,
    "department": "Emergency",
    "recommended_next_step": "Immediate nurse/ED escalation.",
    "confidence": 0.9,
    "mode": "dry_run"
  },
  {
    "patient_ref": "PT-1002",
    "phi_redactions": 0,
    "deterministic_red_flags": [],
    "acuity": "routine",
    "requires_immediate_escalation": false,
    "department": "Primary Care",
    "recommended_next_step": "Schedule standard visit.",
    "confidence": 0.9,
    "mode": "dry_run"
  }
]
```

## Test Results

**Command:** `PYTHONPATH=src pytest tests -v`
```text
tests/test_clinic_intake.py::test_phi_redaction_masks_email_and_phone PASSED [ 50%]
tests/test_clinic_intake.py::test_red_flag_forces_emergent_escalation PASSED [100%]
2 passed in 0.26s
```

## Limitations
- **Not a Clinical Triage Device:** Synthetic-data prototype only; cannot replace licensed clinical triage or emergency dispatch.
- **Regex PHI Masking Scope:** Masks structured patterns (emails, phone numbers, SSNs/MRNs), but unlabeled free-text names or uncommon formats may not be caught.
- **Keyword Red-Flag Rules:** Deterministic red-flag matching errs on the side of escalation and may produce false positives on negated symptoms (e.g., "denies chest pain").
