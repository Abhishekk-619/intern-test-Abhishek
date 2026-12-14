# Kintric AI Course Assistant

Answers learner questions about the *Data Literacy for Managers* course using **only** the course guide (§1–§6), cites the section it used, and says clearly when the guide doesn't cover something instead of guessing.

## Run it (under 10 minutes)

Needs Python 3.10+.

```powershell
cd kintric-ai-course-assistant
python -m venv .venv
.venv\Scripts\Activate.ps1          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

**Web page and API:**

```powershell
uvicorn app.main:app --reload
```

Open http://localhost:8000 to use the chat and the access-deadline checker. The API docs are at http://localhost:8000/docs.

**Evaluation** (prints every question, the answer, and the score):

```powershell
python evaluate.py --no-llm
```

**Tests:**

```powershell
pytest -v
```

No API key is needed for any of the above.

### Optional: use a language model

```powershell
copy .env.example .env
```

Then set `GEMINI_API_KEY` in `.env` (free key at https://aistudio.google.com/). `GEMINI_MODEL` is optional and defaults to `gemini-2.5-flash`. `.env` is in `.gitignore`. Never commit it.

## Which model I used

The submitted results come from the **no-model path**: TF-IDF (Term Frequency–Inverse Document Frequency) retrieval, with the answer taken word for word from the best-matching sentences of the guide. I did not have a model key while building, so the Gemini path is written but **not tested against a live model**. The brief allows this: "build the retrieval part and explain how a model would plug in."

How the model plugs in: `app/assistant.py` → `_llm_answer()` sends the model only the retrieved sections, plus rules (cite §, never invent, use the exact decline sentence). Its answer goes through the same checks: if the model says the guide doesn't cover it, the assistant declines; if a citation is missing, one is added. If the call fails for any reason, the assistant falls back to the no-model answer.

## How it works

```
question
  │
  ├─ 1. Out-of-scope check (price, refunds, university credit, mentors' names) ─► decline
  │
  ├─ 2. Section retrieval (TF-IDF, cosine similarity ≥ 0.10)
  │        no section relevant enough ─► decline
  │
  ├─ 3a. With a key: Gemini answers from the retrieved sections only
  │        model says "not covered" ─► decline
  │
  └─ 3b. No key: the best sentence (or pair of sentences) from the top section,
           quoted word for word ─► "… (§n)."
```

Details that matter:

- **Word-boundary matching** for out-of-scope topics, so "feed**back**" doesn't trigger "fee" and "how much **time**" isn't treated as a price question. Both were bugs in an earlier version.
- **A small, hand-written synonym list** (`app/retriever.py`) bridges words learners use but the guide doesn't: "deadline" → access/weeks, "fail" → attempts/resubmitted, "receive" → arrives/email.
- **Short answers.** The no-model path picks the best sentence, or two adjacent sentences, instead of pasting the whole section. If no passage matches clearly, it shows the whole section rather than risk a wrong snippet.

## Evaluation results

There are 27 questions in `tests/eval_cases.py`: 19 the guide answers and 8 it should decline (5 on topics the brief names, 3 others). An answer counts as correct only if it cites the expected section **and** contains the key fact (e.g. "70%", "5 working days").

Result of `python evaluate.py --no-llm`:

| | Correct |
|---|---|
| **Overall** | **25 / 27 (93%)** |
| Questions the guide answers | 18 / 19 |
| Questions it should decline | 7 / 8 |
| Out-of-scope topics named in the brief | 5 / 5 |

**Known gaps** (kept in the set on purpose, marked as expected failures in pytest):

1. *"Who marks the final project?"* returns the pass-mark sentence instead of "marked by a mentor". The word "marks" matches "pass mark" more strongly. The answer is cited and true, but it doesn't answer the question.
2. *"Can I give feedback on a module?"* should be declined, but the word "module" makes §2 look relevant. Keyword retrieval can't tell "about modules" from "answered by the modules section". The model path (step 3a) is the guard for this kind of question.

Neither gap gives a wrong fact. Both give an irrelevant one. That is why I'd want the model path tested before real learners use it (see `BUSINESS.md`).

pytest also checks that every topic named in the brief is declined (must be 100%), that the overall score stays at or above 90%, the deadline checker's date rules, and the API.

## Make it yours: access-deadline checker

The web page has a **"When did you enrol?"** date box (API: `POST /extension`, logic in `app/deadline.py`). It shows the learner's last day of access, how many days are left, and whether they can still ask for the extension. In the final 14 days it shows a "Heads up" nudge.

**Why this idea:** missing the extension window is the only mistake in the guide that **can't be undone**: "Extensions cannot be granted after access has ended" (§5). The Q&A can state the rule, but a learner who doesn't know their own date won't ask in time. A date calculation turns the rule into "you have 9 days, ask now". It uses only §5, so it adds no new facts. The same function could later drive an automatic reminder email.

## Assumptions

1. The course guide (`app/knowledge_base.json`, copied word for word from the brief) is the only source of truth.
2. "12 weeks of access from the enrolment date" means the last day of access is the day before the 12-week anniversary. If the real system counts differently, one constant changes.
3. Declining is better than a doubtful answer: the brief says a wrong deadline or certificate answer is worse than no answer.
4. A question that mixes an out-of-scope topic with an in-scope one (e.g. "how much does the extension cost?") is declined.
5. Learners write in English, matching the course (§1).

## Project layout

```
app/
  assistant.py       out-of-scope check, answer flow, optional Gemini call
  retriever.py       TF-IDF retrieval + best-passage selection
  deadline.py        access-deadline checker (§5)
  main.py            FastAPI app + web page
  knowledge_base.json  the course guide, §1–§6
tests/
  eval_cases.py      the 27 evaluation questions and the scoring rule
  test_assistant.py  pytest suite (evaluation + edge cases + deadline + API)
evaluate.py          prints the evaluation and score
BUSINESS.md  REVIEW.md  AI_USAGE.md
```

## What I'd do next

1. Run the evaluation with a live model and compare it with the no-model path, especially on the two known gaps.
2. Grow the evaluation from real learner questions (support tickets), since mine are written by me and match the guide's wording more closely than real learners will.
3. Add a "Was this right?" button that logs question and answer for weekly review.
