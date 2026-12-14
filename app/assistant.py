"""
AI Course Assistant core logic.

Flow: out-of-scope check -> section retrieval (decline if nothing relevant)
-> answer from the retrieved text only (LLM if a key is set, otherwise the
best-matching guide sentences) -> make sure a §-citation is present.
"""
import os
import re
import textwrap
from typing import Optional

from dotenv import load_dotenv

from .retriever import CourseRetriever

load_dotenv()

_GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
_GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

FALLBACK_MSG = (
    "Sorry, the course guide doesn't cover that, so I can't give you a "
    "reliable answer. Please ask learner support through the Help button "
    "on the course page."
)

# Topics the brief names as NOT covered by the guide (price, refunds,
# university credit, mentors' names) plus close variants. Matched on word
# boundaries so e.g. "feedback" does not trigger "fee" and
# "how much time" is not mistaken for a price question.
_UNSUPPORTED_PATTERNS: list[str] = [
    # price / cost / payment
    r"\b(cost|costs|price|prices|pricing|fee|fees|pay|paying|payment|payments|"
    r"instal+ments?|discount|discounts|charge|charged|charges)\b",
    r"\bhow much (is|does|do|will)\b(?!.*\b(time|hours?|weeks?|days?)\b)",
    # refunds / cancellation
    r"\b(refund|refunds|refunded|money back|cancel|cancellation)\b",
    # university / academic credit
    r"\b(university|college|academic)\b.*\bcredits?\b",
    r"\bcredits?\b.*\b(university|college|academic)\b",
    r"\b(accredited|accreditation|credit transfer)\b",
    # mentors' / instructors' names
    r"\bnames?\b.*\b(mentors?|instructors?|teachers?|tutors?)\b",
    r"\b(mentors?|instructors?|teachers?|tutors?)'?s?\b.*\bnames?\b",
    r"\bwho (is|are|will be) (the |my |our )?(mentors?|instructors?|teachers?|tutors?)\b",
    r"\bwho (teaches|is teaching)\b",
]
_UNSUPPORTED_RE = [re.compile(p, re.IGNORECASE) for p in _UNSUPPORTED_PATTERNS]


def _is_unsupported(question: str) -> bool:
    """Return True if the question matches a known out-of-scope topic."""
    return any(p.search(question) for p in _UNSUPPORTED_RE)


SYSTEM_PROMPT = textwrap.dedent("""
    You are a helpful course assistant for the Data Literacy for Managers
    online course. Answer questions using ONLY the course sections provided
    below. Do not use any outside knowledge.

    Rules:
    - Every factual statement MUST include a citation like (§1) through (§6)
      referring to the section it came from.
    - If the provided sections do not contain enough information to answer the
      question, respond with exactly:
        "I'm sorry, that information isn't covered in the course guide I have."
    - Never invent facts, prices, names, or policies not in the sections.
    - Keep answers to one to three short sentences in plain language.
""").strip()


def _build_context(sections: list) -> str:
    return "\n\n".join(
        f"{s['section']} {s['title']}:\n{s['content']}" for s in sections
    )


def _llm_answer(context: str, question: str) -> Optional[str]:
    """Ask Gemini, grounded on the retrieved sections. None on any failure."""
    try:
        from google import genai  # type: ignore

        client = genai.Client(api_key=_GEMINI_API_KEY)
        prompt = (
            f"{SYSTEM_PROMPT}\n\n"
            f"=== Provided course sections ===\n{context}\n\n"
            f"=== Learner question ===\n{question}"
        )
        response = client.models.generate_content(model=_GEMINI_MODEL, contents=prompt)
        return (response.text or "").strip() or None
    except Exception:
        return None


def _validate_citation(answer: str, sections: list) -> bool:
    return any(re.search(re.escape(s["section"]), answer) for s in sections)


def _result(question: str, answer: str, sections: list, supported: bool, source: str) -> dict:
    return {
        "question": question,
        "answer": answer,
        "sections": sections,
        "supported": supported,
        "source": source,
    }


class CourseAssistant:
    def __init__(self, knowledge_base_path: Optional[str] = None, use_llm: Optional[bool] = None):
        self.retriever = CourseRetriever(knowledge_base_path)
        self.use_llm = bool(_GEMINI_API_KEY) if use_llm is None else use_llm

    def answer(self, question: str) -> dict:
        question = (question or "").strip()
        if not question:
            return _result(question, "Please ask a question.", [], False, "declined")

        # Guard 1: topics the brief says the guide does not cover.
        if _is_unsupported(question):
            return _result(question, FALLBACK_MSG, [], False, "declined")

        # Guard 2: nothing in the guide is relevant enough.
        retrieved = self.retriever.retrieve(question)
        if not retrieved:
            return _result(question, FALLBACK_MSG, [], False, "declined")

        if self.use_llm:
            llm_text = _llm_answer(_build_context(retrieved), question)
            if llm_text:
                section_ids = [s["section"] for s in retrieved]
                lower = llm_text.lower()
                if any(p in lower for p in ("isn't covered", "not covered", "i'm sorry")):
                    # Guard 3: the model itself says the sections don't answer it.
                    return _result(question, FALLBACK_MSG, [], False, "declined")
                if not _validate_citation(llm_text, retrieved):
                    llm_text += f" ({', '.join(section_ids)})"
                return _result(question, llm_text, section_ids, True, "llm")

        # No model (or the model call failed): answer with the guide's own words.
        top = retrieved[0]
        passage = self.retriever.best_passage(question, top)
        answer = f"{passage.rstrip('.')} ({top['section']})."
        return _result(question, answer, [top["section"]], True, "extractive")
