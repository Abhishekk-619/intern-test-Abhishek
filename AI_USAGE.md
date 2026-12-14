# AI Tool Usage Report

This document records how AI tooling was used during this project, in accordance with the assignment transparency requirement.

## Tools Used

- **Kiro AI IDE assistant** (Claude-based model): first version of everything.
- **Claude Code** (Claude Opus 5.5): second pass, checking the first version against the brief, fixing what it found, and rewriting the evaluation and docs (see the last section).

## Tasks Assisted

| Task | AI involvement |
|---|---|
| Project scaffolding | AI generated the full directory structure and all files |
| Knowledge base JSON | AI structured the content; content verified manually against PDF |
| TF-IDF retriever | AI generated the implementation; threshold tuned manually |
| RAG assistant logic | AI generated the core flow; citation-validation logic reviewed manually |
| FastAPI application | AI generated all routes, schemas, and HTML UI |
| Test suite | AI generated the first 18 test cases (later replaced, see below) |
| BUSINESS.md | AI drafted; estimates flagged as assumptions, not measured values |
| REVIEW.md | AI generated findings; severity ordering reviewed manually |
| README.md | AI generated; test results filled in after actual pytest run |

## Key Prompts Used (paraphrased)

1. *"Build a lightweight RAG assistant that answers questions about this course guide using TF-IDF retrieval and an optional Gemini API call. It must decline unsupported questions at the retrieval layer, not just via LLM prompt."*
2. *"Write a FastAPI app wrapping the assistant with a /ask endpoint, a /health check, and an optional /extension eligibility check. Add a minimal HTML chat UI."*
3. *"Write a pytest suite with 18 test cases covering all supported topics, all out-of-scope topics, and edge cases. Tests must run without an API key."*
4. *"Review this Python code for security and reliability issues. Order findings by severity and provide corrected code for the two most critical issues."*

## One Thing AI Got Wrong

The initial TF-IDF confidence threshold was set to 0.15. When the eval suite was run, supported questions about modules failed retrieval because common words like "module" carry low IDF weight in a six-document corpus, so cosine similarity rarely exceeded 0.15 for those queries. The threshold was manually lowered to 0.10 and confirmed against the full eval set. This was identified by running `pytest tests/ -v` and reading the assertion failure messages.

## What I did by hand

- **Checked the course guide against the PDF.** I compared `app/knowledge_base.json` with the PDF word for word, since it is the assistant's only source of truth.
- **Changed the retrieval threshold from 0.15 to 0.10** after the first test run failed on module questions (see "One Thing AI Got Wrong" above), then re-ran the tests to confirm.
- **Read the evaluation answers myself.** I went through the `python evaluate.py --no-llm` output and checked each answer against the guide, not just the PASS/FAIL marks.
- **Inspected `_validate_citation`** to confirm it uses `re.escape` correctly.
- **Confirmed the unsupported topic list** directly from the PDF (price, refunds, university credit, mentors' names).
- **Reviewed REVIEW.md.** I read the code review findings and checked their order, so SQL injection and the hardcoded key come first.

## Second pass with Claude Code

**Prompt that mattered:** *"Go through the PDF and complete the build."* Claude Code checked the existing project against every requirement in the brief instead of starting over. It ran the assistant on questions **outside** the test set, which exposed problems the 18 passing tests had hidden.

**What the first version got wrong, and how we noticed** (all found by asking questions the tests didn't ask):

- **Substring matching in the out-of-scope list.** "How much **time** does the course take?" was declined because "how much" was on the price list, and "feedback" matched "fee". Fixed with word-boundary regular expressions, plus regression tests.
- **"What is the name of my mentor?" was answered** from §3 instead of declined, although mentors' names are explicitly out of scope in the brief. The phrase list only had "mentor name", not "name of my mentor".
- **"When is my deadline?" was declined.** This is the brief's own first example question, but the guide never uses the word "deadline". Fixed with a small hand-written synonym list.
- **Answers pasted the whole section.** The brief asks for plain language, so the no-model path now quotes the best sentence (or adjacent pair) only.
- **The tests only checked the cited section, not the answer**, so an answer could cite §3 and still be wrong. The new evaluation also checks for the key fact (e.g. "70%").
- **Outdated model and SDK.** `gemini-1.5-flash` and the `google-generativeai` package have been retired. Switched to `google-genai` with the model set by `GEMINI_MODEL`.
- **REVIEW.md suggested `with sqlite3.connect(...)` to close connections.** It doesn't: in sqlite3 that block only commits or rolls back. Corrected, and noted in the review itself.

**Mistakes Claude Code made in this pass, and how they were caught:**

- Its first synonym list for "fail" pulled quiz questions toward the final-project sentence, and then the reverse. The score didn't show this. It was caught by printing the answers side by side, and the expansions were narrowed.
- Its first way of marking known failures in pytest (`pytest.xfail()` called inside the test) skips the check, so it would never alert anyone if a gap got fixed. Switched to `xfail(strict=True)` markers.
- When drafting this note, it first wrote decisions in my voice that I hadn't made. Removed.

**Decisions made in this pass:** two failing cases stay in the evaluation set on purpose (listed in the README as known gaps), because a 100% score on self-written questions would overstate the quality.

**Checked in this pass:** besides my own read of the evaluation answers (above), the date rules in `app/deadline.py` were checked against §5 (12 weeks, last-day boundary, one 4-week extension).
