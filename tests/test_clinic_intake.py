from __future__ import annotations

from clinic_intake.schemas import IntakeInput, redact_phi
from clinic_intake.triager import IntakeTriager


def test_phi_redaction_masks_email_and_phone() -> None:
    masked, count = redact_phi("Call 555-234-5678 or email alice@example.com, SSN 123-45-6789.")
    assert count == 3
    assert "555-234-5678" not in masked
    assert "alice@example.com" not in masked
    assert "123-45-6789" not in masked


def test_red_flag_forces_emergent_escalation() -> None:
    triager = IntakeTriager(dry_run=True)
    res = triager.triage(
        IntakeInput(
            patient_ref="PT-1",
            age=62,
            chief_complaint="Sudden chest pain and shortness of breath",
            notes="Contact 555-111-2222",
        )
    )
    assert res.acuity == "emergent"
    assert res.requires_immediate_escalation is True
    assert res.phi_redactions == 1
    assert "chest pain" in res.deterministic_red_flags
