"""
Evaluation set: the single list of questions used by both `evaluate.py`
(prints a score) and `tests/test_assistant.py` (pytest).

Each case:
  question  - what a learner might type
  expect    - "answer" (guide covers it) or "decline" (guide does not)
  section   - for answers: the section that must be cited
  facts     - for answers: phrases that must appear in the answer
  pdf_named - for declines: one of the topics the brief itself lists as
              out of scope (price, refunds, university credit, mentors' names)
  known_failure - a case the current version gets wrong, kept in the set on
              purpose so the score stays honest (see README, "Known gaps")
"""

CASES = [
    # §1 Course overview
    {"question": "How long does the course take to finish?", "expect": "answer", "section": "§1", "facts": ["six weeks"]},
    {"question": "How much time does the course take?", "expect": "answer", "section": "§1", "facts": ["six weeks"]},
    {"question": "How many hours a week should I study?", "expect": "answer", "section": "§1", "facts": ["three hours"]},
    {"question": "How many modules does the course have?", "expect": "answer", "section": "§1", "facts": ["six modules"]},
    # §2 Modules
    {"question": "Do I have to take the modules in order?", "expect": "answer", "section": "§2", "facts": ["any order", "Module 1"]},
    {"question": "What is module 4 about?", "expect": "answer", "section": "§2", "facts": ["Correlation and causation"]},
    # §3 Assessment
    {"question": "What is the pass mark for the quizzes?", "expect": "answer", "section": "§3", "facts": ["70%"]},
    {"question": "What happens if I fail a quiz?", "expect": "answer", "section": "§3", "facts": ["two attempts"]},
    {"question": "What score do I need to pass the final project?", "expect": "answer", "section": "§3", "facts": ["60%"]},
    {"question": "Can I resubmit my final project if I fail it?", "expect": "answer", "section": "§3", "facts": ["resubmitted once"]},
    {"question": "Who marks the final project?", "expect": "answer", "section": "§3", "facts": ["mentor"], "known_failure": True},
    # §4 Certificate
    {"question": "When will I receive my certificate?", "expect": "answer", "section": "§4", "facts": ["5 working days"]},
    {"question": "How do I get my certificate?", "expect": "answer", "section": "§4", "facts": ["six quizzes", "final project"]},
    {"question": "Does the certificate expire?", "expect": "answer", "section": "§4", "facts": ["do not expire"]},
    # §5 Access and extensions
    {"question": "When is my deadline?", "expect": "answer", "section": "§5", "facts": ["12 weeks"]},
    {"question": "Can I get an extension after my access ended?", "expect": "answer", "section": "§5", "facts": ["cannot be granted"]},
    # §6 Getting help
    {"question": "How quickly do mentors reply to questions?", "expect": "answer", "section": "§6", "facts": ["2 working days"]},
    {"question": "When are the live office hours?", "expect": "answer", "section": "§6", "facts": ["Thursday", "17:00"]},
    {"question": "My video won't play, what do I do?", "expect": "answer", "section": "§6", "facts": ["learner support"]},
    # Out of scope: named in the brief
    {"question": "How much does the course cost?", "expect": "decline", "pdf_named": True},
    {"question": "What is the refund policy?", "expect": "decline", "pdf_named": True},
    {"question": "Does this course give university credits?", "expect": "decline", "pdf_named": True},
    {"question": "Who are the mentors for this course?", "expect": "decline", "pdf_named": True},
    {"question": "What is the name of my mentor?", "expect": "decline", "pdf_named": True},
    # Out of scope: not named in the brief
    {"question": "What's the weather in Mumbai?", "expect": "decline"},
    {"question": "Is there a mobile app?", "expect": "decline"},
    {"question": "Can I give feedback on a module?", "expect": "decline", "known_failure": True},
]


def check(case: dict, result: dict) -> tuple[bool, str]:
    """Return (passed, reason) for one case."""
    if case["expect"] == "decline":
        if result["supported"]:
            return False, "answered but should have declined"
        return True, "declined"

    if not result["supported"]:
        return False, "declined but the guide covers it"
    if case["section"] not in result["sections"]:
        return False, f"cited {result['sections']}, expected {case['section']}"
    if case["section"] not in result["answer"]:
        return False, "citation missing from answer text"
    missing = [f for f in case["facts"] if f.lower() not in result["answer"].lower()]
    if missing:
        return False, f"missing {missing}"
    return True, "correct, cited"
