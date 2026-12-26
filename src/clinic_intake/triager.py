"""Clinical intake triage engine with deterministic red-flag override."""

from __future__ import annotations

import json
import os
import time
from typing import Any

import requests
from pydantic import ValidationError

from clinic_intake.schemas import (
    ClinicalIntakeAI,
    IntakeInput,
    IntakeTriageResult,
    detect_red_flags,
    redact_phi,
)

SYSTEM_PROMPT = """You are a clinical intake triage assistant (decision support only,
NOT diagnosis).
Given redacted patient intake text, return ONLY valid JSON:
- "acuity": "routine" | "urgent" | "emergent"
- "department": e.g. "Emergency", "Primary Care", "Cardiology", "Dermatology"
- "symptoms": array of short symptom strings
- "medications_mentioned": array of strings
- "allergies_mentioned": array of strings
- "clinician_summary": concise 1-2 sentence handoff note for the triage nurse
- "recommended_next_step": specific intake/scheduling action
- "confidence": float 0.0-1.0
"""


def _extract_json(raw: str) -> dict[str, Any]:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:].strip()
    return json.loads(cleaned)


class IntakeTriager:
    def __init__(
        self,
        api_key: str = "",
        base_url: str = "https://api.openai.com/v1",
        model: str = "gpt-4o-mini",
        dry_run: bool = False,
    ) -> None:
        self.api_key = api_key.strip()
        self.base_url = base_url.strip().rstrip("/")
        self.model = model.strip()
        self.dry_run = dry_run or not bool(self.api_key)
        self.session = requests.Session()

    @classmethod
    def from_env(cls, force_dry_run: bool = False) -> IntakeTriager:
        return cls(
            api_key=os.getenv("LLM_API_KEY", ""),
            base_url=os.getenv("LLM_BASE_URL", "https://api.openai.com/v1"),
            model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
            dry_run=force_dry_run,
        )

    def triage(self, intake: IntakeInput) -> IntakeTriageResult:
        raw_text = f"Age: {intake.age}\nComplaint: {intake.chief_complaint}\nNotes: {intake.notes}"
        redacted_text, redaction_count = redact_phi(raw_text)
        red_flags = detect_red_flags(redacted_text)

        if self.dry_run:
            acuity = "emergent" if red_flags else "routine"
            ai = ClinicalIntakeAI(
                acuity=acuity,
                department="Emergency" if red_flags else "Primary Care",
                symptoms=red_flags or [intake.chief_complaint[:60]],
                medications_mentioned=[],
                allergies_mentioned=[],
                clinician_summary=f"Patient (age {intake.age}) reports: {intake.chief_complaint}",
                recommended_next_step=(
                    "Immediate nurse/ED escalation." if red_flags else "Schedule standard visit."
                ),
                confidence=0.90,
            )
            mode = "dry_run"
        else:
            ai = self._call_llm(redacted_text)
            mode = "live"

        # Deterministic safety override: never downgrade a detected red flag
        final_acuity = "emergent" if red_flags else ai.acuity
        escalate = final_acuity == "emergent" or ai.confidence < 0.75

        return IntakeTriageResult(
            patient_ref=intake.patient_ref,
            phi_redactions=redaction_count,
            deterministic_red_flags=red_flags,
            acuity=final_acuity,
            requires_immediate_escalation=escalate,
            department="Emergency" if red_flags else ai.department,
            symptoms=ai.symptoms,
            clinician_summary=ai.clinician_summary,
            recommended_next_step=ai.recommended_next_step,
            confidence=ai.confidence,
            mode="live" if mode == "live" else "dry_run",
        )

    def _call_llm(self, redacted_text: str) -> ClinicalIntakeAI:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": redacted_text},
        ]
        last_err: Exception | None = None
        for attempt in range(1, 4):
            try:
                resp = self.session.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": self.model,
                        "response_format": {"type": "json_object"},
                        "temperature": 0.0,
                        "messages": messages,
                    },
                    timeout=30,
                )
                resp.raise_for_status()
                content = resp.json()["choices"][0]["message"]["content"]
                return ClinicalIntakeAI.model_validate(_extract_json(content))
            except (json.JSONDecodeError, ValidationError, requests.RequestException) as err:
                last_err = err
                if attempt < 3:
                    time.sleep(attempt)
        raise RuntimeError(f"Intake triage failed: {last_err}")
