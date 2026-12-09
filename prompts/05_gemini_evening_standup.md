# OPTIONAL: a personal evening stand-up in the Gemini app

This is optional and personal. The PM of record for your team is the daily PM review in GitHub Actions (`.github/workflows/pm-review.yml`), which reads your repository. A Gemini app schedule cannot read a private repository, so it only knows what you paste into it. Use it if a nudge every evening helps you keep your own work honest.

## What the free plan allows (checked against Google's help pages on 5 Dec 2026)

| Feature | How to create it | Free-plan limits |
|---|---|---|
| A scheduled action in a chat | At gemini.google.com, type the prompt and say when and how often it should run; Gemini replies with a summary of the schedule | Up to 10 active schedules; you choose the delivery time, and Gemini prepares the response within the hour before it |
| A scheduled task | Click "Task" below the text box, or open "Scheduled" in the sidebar and choose "Create a scheduled task" | Up to 10 active schedules; runs at most once a day, within an overnight, daytime or evening window; run times are approximate |

Both need History switched on. Scheduled tasks also need you to be 18 or over and signed in with a personal Google account. Google is still rolling these features out, so your account may not have them yet. Menu names can change; if a label below differs on your screen, follow Google's help pages "Schedule actions in Gemini Apps" and "Create and manage schedules for tasks".

A scheduled action in a chat suits a stand-up best, because you choose the time and you answer in the same chat.

## Set it up

1. Open gemini.google.com with History switched on.
2. Paste the prompt below, after replacing the evening time with one that suits you, at least two hours before the 23:59 IST gate.
3. Check that Gemini replies with a summary of the schedule. You can find, edit, pause or delete it later under "Scheduled" in the sidebar.
4. Each evening, answer in that chat and paste the evidence with each answer: `git log --oneline --author="your name" --since=yesterday`, the line from a results file that moved, and the link to your pull request.

## The prompt

```
Every day at [your evening time], from Mon 7 Dec to Sun 20 Dec 2026, run my Build 3 stand-up.

Context: I am one member of a four-person squad building auto-triage for a bank's support
inbox. Every message goes to one of seven queues or to a person, and a fraud message must
never wait in the wrong queue. Our gates close at 23:59 IST: Stage 1 framing on Mon 7 Dec,
Stage 2 baseline on Tue 8 Dec, Stage 3 neural model on Wed 9 Dec, Stage 4 freeze on Thu 10 Dec,
presentations on Fri 11 or Sat 12 Dec, improved submission by Sun 20 Dec (proposed).

Each evening, start by naming today's gate and how many hours remain until it closes. Then ask
me these four questions, one at a time, and wait for each answer:
1. What did I merge today? (I will paste my git log lines and pull request links.)
2. Which number moved, from what to what, and which results file shows it?
3. What blocks me, and who can unblock it tonight?
4. What will I defend tomorrow if someone asks me why, and what is my evidence?

Rules for you: be strict. If an answer has no evidence (a commit, a pull request or a file),
say so and ask for it. If I describe work as done that is not merged, call it not done. If my
answer to question 4 has no number, ask for one. Do not write code, do not suggest models,
thresholds or numbers, and do not praise. Finish with one sentence: the single most important
thing I must finish before the next gate.
```
