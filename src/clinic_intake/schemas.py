"""Pydantic schemas and deterministic PHI redaction + red-flag clinical safety rules."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field

RED_FLAG_KEYWORDS = (
    "chest pain",
    "shortness of breath",
    "difficulty breathing",
    "stroke",
    "slurred speech",
    "facial droop",
    "unconscious",
    "severe bleeding",
    "suicidal",
    "anaphylaxis",
)


def redact_phi(text: str) -> tuple[str, int]:
    """Mask common PHI patterns (emails, phone numbers, SSNs) before external LLM calls."""
    count = 0
    patterns = [
        (r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", "[REDACTED_EMAIL]"),
        (r"\b\d{3}-\d{2}-\d{4}\b", "[REDACTED_SSN]"),
        (r"\b(?:\+?\d{1,3}[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}\b", "[REDACTED_PHONE]"),
    ]
    cleaned = text
    for pattern, repl in patterns:
        cleaned, n = re.subn(pattern, repl, cleaned)
        count += n
    return cleaned, count


def detect_red_flags(text: str) -> list[str]:
    lower = text.lower()
    return [kw for kw in RED_FLAG_KEYWORDS if kw in lower]


class IntakeInput(BaseModel):
    patient_ref: str
    age: int = Field(..., ge=0, le=120)
    chief_complaint: str = Field(..., min_length=1)
    notes: str = ""


class ClinicalIntakeAI(BaseModel):
    acuity: Literal["routine", "urgent", "emergent"]
    department: str
    symptoms: list[str] = Field(default_factory=list)
    medications_mentioned: list[str] = Field(default_factory=list)
    allergies_mentioned: list[str] = Field(default_factory=list)
    clinician_summary: str
    recommended_next_step: str
    confidence: float = Field(..., ge=0.0, le=1.0)


class IntakeTriageResult(BaseModel):
    patient_ref: str
    phi_redactions: int
    deterministic_red_flags: list[str]
    acuity: Literal["routine", "urgent", "emergent"]
    requires_immediate_escalation: bool
    department: str
    symptoms: list[str]
    clinician_summary: str
    recommended_next_step: str
    confidence: float
    mode: Literal["live", "dry_run"]
