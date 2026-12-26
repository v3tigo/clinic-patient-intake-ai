# Healthcare AI: Patient Intake, PHI Redaction & Red-Flag Triage

Decision-support intake triage pipeline for clinics: masks PHI (emails, phones, SSNs) before external LLM calls, enforces deterministic emergency red-flag escalation (`chest pain`, `shortness of breath`, `stroke`, etc.), and outputs structured clinician handoff notes.

> **Disclaimer:** Clinical decision-support prototype only — not a medical device. All emergent flags require immediate clinician review.

```bash
pip install -e ".[dev]"
pytest -v
clinic-intake --input samples/intake_batch.json --dry-run
```
