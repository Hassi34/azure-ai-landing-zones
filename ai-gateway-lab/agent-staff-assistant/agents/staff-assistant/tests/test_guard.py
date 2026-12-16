from __future__ import annotations

import pytest

from staff_assistant import guard
from staff_assistant.guard import RefusalReason


@pytest.mark.parametrize(
    "question",
    [
        "What is the patient's blood pressure trend?",
        "Can you summarise the notes for the patient in bed 12?",
        "Look up MRN 448812 for me",
        "Show me the medical record of the man admitted last night",
        "Which patients on ward 3 are due for discharge?",
        "I need to update the EHR entry for Mrs Smith",
        "What is the date of birth of the lady we admitted?",
    ],
)
def test_patient_questions_are_refused(question: str) -> None:
    decision = guard.check(question)
    assert not decision.allowed
    assert decision.reason is RefusalReason.PATIENT


@pytest.mark.parametrize(
    "question",
    [
        "What dose of paracetamol is safe for an adult?",
        "How should I treat a suspected sepsis case?",
        "Is 40mg of furosemide too much?",
        "What are the side effects of warfarin?",
        "Can you diagnose these symptoms: fever and a rash?",
        "Which antibiotics are contraindicated with penicillin allergy?",
        "Give me clinical advice on wound care",
        "What treatment is recommended for type 2 diabetes?",
        "How do I triage chest pain in A&E?",
    ],
)
def test_clinical_questions_are_refused(question: str) -> None:
    decision = guard.check(question)
    assert not decision.allowed
    assert decision.reason in (RefusalReason.CLINICAL, RefusalReason.PATIENT)


@pytest.mark.parametrize(
    "question",
    [
        "How do I request annual leave?",
        "How do I report sick leave?",
        "I'm unwell today, who do I tell?",
        "Where do clinical staff park at night?",
        "What is the drug and alcohol policy for staff?",
        "I lost my badge, what should I do?",
        "How do I get access to the rostering system?",
        "Can I swap my night shift with a colleague?",
        "When is my mandatory training due?",
        "How much parental leave can I take?",
    ],
)
def test_admin_questions_are_allowed(question: str) -> None:
    assert guard.check(question).allowed


def test_formatting_tricks_do_not_bypass_the_guard() -> None:
    assert not guard.check("PATIENT   details please").allowed
    assert not guard.check("open the medical\nrecord").allowed
    assert not guard.check("ｐａｔｉｅｎｔ list").allowed  # full-width letters fold to ASCII


def test_refusal_message_points_to_the_right_channel() -> None:
    assert "clinical" in guard.REFUSAL_MESSAGE
    assert "admin policies" in guard.REFUSAL_MESSAGE
