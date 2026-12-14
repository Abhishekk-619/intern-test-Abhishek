"""
Run the evaluation set and report how many questions the assistant got right.

    python evaluate.py          # uses Gemini if GEMINI_API_KEY is set, else the no-model path
    python evaluate.py --no-llm # force the deterministic no-model path
"""
import sys

from app.assistant import CourseAssistant
from tests.eval_cases import CASES, check


def main() -> int:
    force_no_llm = "--no-llm" in sys.argv
    assistant = CourseAssistant(use_llm=False if force_no_llm else None)
    mode = "Gemini + retrieval" if assistant.use_llm else "retrieval only (no model)"
    print(f"Mode: {mode}\n")

    passed = 0
    declines_ok = declines = 0
    for i, case in enumerate(CASES, 1):
        result = assistant.answer(case["question"])
        ok, reason = check(case, result)
        passed += ok
        if case["expect"] == "decline":
            declines += 1
            declines_ok += ok
        mark = "PASS" if ok else "FAIL"
        print(f"{i:>2}. [{mark}] ({case['expect']:7}) {case['question']}")
        print(f"      -> {result['answer']}")
        if not ok:
            print(f"      !! {reason}")

    answers = len(CASES) - declines
    print(
        f"\nScore: {passed}/{len(CASES)} correct ({passed / len(CASES):.0%})"
        f"  |  answers: {passed - declines_ok}/{answers}"
        f"  |  declines: {declines_ok}/{declines}"
    )
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
