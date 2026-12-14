"""
Tests for the AI Course Assistant. Run with: pytest -v

Runs without an API key: the assistant is forced onto the deterministic
no-model path so results are repeatable.
"""
from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.assistant import CourseAssistant
from app.deadline import access_status
from app.main import app
from tests.eval_cases import CASES, check


@pytest.fixture(scope="module")
def assistant():
    return CourseAssistant(use_llm=False)


# ---- Evaluation set (same cases as evaluate.py) ----------------------------

# Known failures are expected to fail. strict=True: if one starts passing,
# the test run flags it so the case (and the README) get updated.
_PARAMS = [
    pytest.param(
        c,
        id=c["question"],
        marks=pytest.mark.xfail(strict=True, reason="known gap, see README")
        if c.get("known_failure") else (),
    )
    for c in CASES
]


@pytest.mark.parametrize("case", _PARAMS)
def test_eval_case(assistant, case):
    ok, reason = check(case, assistant.answer(case["question"]))
    assert ok, reason


def test_every_brief_named_out_of_scope_topic_is_declined(assistant):
    """The brief lists price, refunds, university credit and mentors' names.
    Answering any of these is the costliest mistake, so this must be 100%."""
    for case in (c for c in CASES if c.get("pdf_named")):
        assert not assistant.answer(case["question"])["supported"], case["question"]


def test_overall_score_meets_bar(assistant):
    passed = sum(check(c, assistant.answer(c["question"]))[0] for c in CASES)
    assert passed / len(CASES) >= 0.90


# ---- Edge cases -------------------------------------------------------------

@pytest.mark.parametrize("q", ["", "   "])
def test_empty_question_declined(assistant, q):
    assert not assistant.answer(q)["supported"]


@pytest.mark.parametrize("q", [
    "Can I give feedback on the forum?",  # "fee" inside "feedback"
    "How much time per week do I need?",  # "how much" without a price
])
def test_no_false_out_of_scope_match(assistant, q):
    from app.assistant import _is_unsupported
    assert not _is_unsupported(q)


# ---- Access-deadline checker (§5) ------------------------------------------

def test_deadline_plenty_of_time():
    s = access_status(date(2026, 1, 1), today=date(2026, 1, 15))
    assert s.access_ends == date(2026, 3, 25)  # 12 weeks, last day inclusive
    assert s.can_request_extension
    assert "§5" in s.message


def test_deadline_nudges_in_last_two_weeks():
    s = access_status(date(2026, 1, 1), today=date(2026, 3, 18))
    assert s.days_left == 7
    assert s.can_request_extension
    assert "Heads up" in s.message


def test_deadline_last_day_still_allows_extension():
    s = access_status(date(2026, 1, 1), today=date(2026, 3, 25))
    assert s.days_left == 0
    assert s.can_request_extension


def test_deadline_after_access_ended():
    s = access_status(date(2026, 1, 1), today=date(2026, 3, 26))
    assert not s.can_request_extension
    assert "cannot be granted" in s.message


def test_deadline_with_extension_used():
    s = access_status(date(2026, 1, 1), today=date(2026, 3, 26), extension_used=True)
    assert s.access_ends == date(2026, 4, 22)  # 16 weeks
    assert not s.can_request_extension  # only one extension allowed


def test_deadline_future_enrolment_rejected():
    with pytest.raises(ValueError):
        access_status(date(2026, 5, 1), today=date(2026, 1, 1))


# ---- API ---------------------------------------------------------------------

def test_api_ask_and_extension():
    client = TestClient(app)
    assert client.get("/health").json() == {"status": "ok"}

    r = client.post("/ask", json={"question": "Does the certificate expire?"})
    assert r.status_code == 200 and "§4" in r.json()["answer"]

    assert client.post("/ask", json={"question": "  "}).status_code == 422

    r = client.post("/extension", json={"enrolment_date": "2026-01-01", "today": "2026-03-18"})
    assert r.status_code == 200 and r.json()["days_left"] == 7
