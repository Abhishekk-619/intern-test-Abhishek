# Business note: should we put this in front of learners?

**Short answer:** yes for a small pilot once the model path passes the evaluation, but not yet as the only channel. The no-model version I built gets 25/27 (93%) right and never states a wrong fact. It still answers 1 in 8 off-topic questions with an irrelevant sentence instead of declining.

## 1. Who is it for?

- **Learners** asking routine "rules" questions (deadlines, quiz attempts, pass marks, certificates). Most of all those studying evenings and weekends, when mentors don't reply (forum replies take up to 2 working days, §6). A learner who finds out on Saturday that access ends Sunday can't wait until Tuesday.
- **Corporate customers** (the companies paying for seats): fewer stalled learners, so higher completion rates. Completion is the number their L&D (Learning and Development) team reports upward.
- **Our mentors and support team:** the repeated questions leave their queue, so mentor time goes to the final-project feedback only a person can give.

## 2. Is it good enough?

Before real learners use it, the evaluation should show:

- **100% decline on out-of-scope questions, and 0 wrong facts.** A confident wrong answer about a deadline or certificate is the costliest mistake: the learner acts on it and can't undo it (§5: no extensions after access ends). An unnecessary "I don't know" only costs a support ticket.
- **≥ 90% correct overall** on a set of **at least 100 real learner questions** (from support tickets), not just my 27, which I wrote myself and which match the guide's wording.

Today: 5/5 on the topics the brief names, 7/8 declines overall, 0 wrong facts, 93% overall. The gap is the decline rate on off-topic questions that share words with the guide. The model step is meant to close it, but that is **untested**.

## 3. What does it cost?

*Assumptions: Gemini 2.5 Flash list price of about $0.30 per million input tokens and $2.50 per million output tokens. Check before launch, since prices change.* One answer is about 600 input tokens (rules + two sections + question) and about 80 output tokens, so **≈ $0.0004 per answer**, or about $4 per 10,000 questions. The no-model path costs almost nothing beyond hosting.

*Assumption: a human-handled ticket costs about ₹200–400 ($2.50–5) once you count reading, answering and switching between tasks.* The assistant is therefore thousands of times cheaper per answer. The real saving is the share of tickets it fully resolves. If it resolves 50% of 2,000 routine questions a month, that's about 1,000 tickets, or roughly 40 support hours freed (at about 2–3 minutes each).

## 4. What happens when it is wrong?

- **How we find out:** every answer shows its § citation, so a learner can check the source in one click. A "Was this right?" button logs the question, answer and section. We review every thumbs-down and a random 5% sample each week.
- **What we do:** fix the cause, which is a synonym, the out-of-scope list, or the prompt. Add the question to the evaluation set so it can't come back, and re-run the evaluation before every change ships. If the guide itself is unclear, send it to the course team. A wrong-fact report on deadlines or certificates is treated as urgent: the topic is switched to "please contact support" until it's fixed.

## 5. What next (two weeks)?

1. **Run the evaluation with the live model and real questions.** This is what decides go/no-go, and today the model path is the untested part.
2. **Turn the deadline checker into a reminder** sent automatically 14 days before access ends. It prevents the one mistake that can't be undone, and should lift completion, which is the number customers buy on.
3. **Pilot with one customer cohort** and compare support tickets per learner against a cohort without the assistant.
