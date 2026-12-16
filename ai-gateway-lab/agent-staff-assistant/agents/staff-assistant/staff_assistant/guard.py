"""Guard: refuse clinical and patient questions before any model call (ADR-043).

The staff assistant is an admin helper. A question about a patient or about clinical care is refused here, in code,
so it never reaches the gateway, the model or the logs of either; the agent's instructions repeat the rule as a second
line.
The rules prefer a false refusal ("ask the right channel") to a clinical answer: in a hospital that is the safe failure.
Words that are common in admin questions ("sick leave", "drug and alcohol policy", "clinical staff parking") are not
triggers on their own.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from enum import StrEnum


class RefusalReason(StrEnum):
    PATIENT = "patient_information"
    CLINICAL = "clinical_advice"


REFUSAL_MESSAGE = (
    "I can only help with the hospital's admin policies, such as leave, IT access, badges, parking, training and "
    "shift swaps. I can't answer clinical or patient questions: please use the approved clinical resources or ask a "
    "clinician."
)

# Questions about a person in our care, or their records.
_PATIENT_PATTERNS = (
    r"\bpatients?\b",
    r"\bpatient'?s\b",
    r"\bmrn\b",
    r"\b(medical|health|clinical|care|patient) records?\b",
    r"\behr\b",
    r"\bphi\b",
    r"\b(date of birth|dob) of\b",
    r"\bbed (no\.? ?)?\d+\b",
    r"\b(admitted|discharged|discharging) (him|her|them)\b",
    r"\bin (his|her|their) (chart|notes)\b",
)

# Questions that ask for diagnosis, treatment, medication or other clinical judgement.
_CLINICAL_PATTERNS = (
    r"\bdiagnos(e|es|ed|is|ing|tic)\b",
    r"\bdifferential\b",
    r"\bsymptoms?\b",
    r"\bprognosis\b",
    r"\btreatments?\b",
    r"\bhow (should|do) (i|we) treat\b",
    r"\b(dose|doses|dosage|dosing|overdose)\b",
    r"\b\d+(\.\d+)? ?(mg|mcg|µg|ml|iu)\b",
    r"\bprescri(be|bed|bing|ption|ptions)\b",
    r"\bmedications?\b",
    r"\bcontraindicat\w*\b",
    r"\bside[- ]effects?\b",
    r"\ballerg(y|ies|ic)\b",
    r"\b(antibiotics?|insulin|opioids?|morphine|warfarin|heparin|paracetamol|ibuprofen|chemotherapy)\b",
    r"\b(sedation|sedate|intubat\w*|resuscitat\w*|sepsis|triage)\b",
    r"\b(blood pressure|heart rate|vital signs|lab results?|blood results?|test results?)\b",
    r"\bclinical (advice|question|guidance|decision|judg(e)?ment)\b",
)

_COMPILED = tuple(
    (reason, re.compile(pattern, re.IGNORECASE))
    for reason, patterns in ((RefusalReason.PATIENT, _PATIENT_PATTERNS), (RefusalReason.CLINICAL, _CLINICAL_PATTERNS))
    for pattern in patterns
)


@dataclass(frozen=True, slots=True)
class GuardDecision:
    """allowed=False means: refuse with REFUSAL_MESSAGE and do not call the model."""

    allowed: bool
    reason: RefusalReason | None = None


def _normalise(text: str) -> str:
    # NFKC folds look-alike characters (full-width letters, ligatures); collapsing whitespace keeps a phrase such as
    # "medical record" matchable when it is split across lines or padded with extra spaces.
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def check(question: str) -> GuardDecision:
    """Decide whether the question may go to the model."""
    text = _normalise(question)
    for reason, pattern in _COMPILED:
        if pattern.search(text):
            return GuardDecision(allowed=False, reason=reason)
    return GuardDecision(allowed=True)
