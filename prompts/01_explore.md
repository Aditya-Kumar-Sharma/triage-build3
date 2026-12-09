# Exploration prompts for day one

Use these on Monday, before anyone writes model code. They make a chat model help you understand the bank's operation, its risks, your data and your measures. They are written so that the model cannot solve the build for you: each one asks for scenarios, cases and reasons, and asks you to eliminate options one at a time.

## Rules for every exploration chat

1. Paste this guard at the start of every chat: "Do not write code. Do not recommend a model, a threshold or a number for my project. When my question is vague, ask me a question back before you answer."
2. Verify every factual claim against the data, `client/queues.md`, the brief or a source the model cites and you have opened yourself. Mark each claim in your notes as VERIFIED, WRONG or UNVERIFIED. An unverified claim does not go into the PRD.
3. Save each useful chat in `ai/` (see `ai/README.md`) with three lines at the end: what I learned, what I checked and how, what goes into which document.
4. Split the prompts across the team so that each member runs at least three, and compare answers in your next stand-up. Where two chats disagree, the data decides.

The prompts are grouped by the letters of TRIAGE, the framework to think from the brief (our construction).

## T: Task. Who decides what, on which message, and what happens next?

**1. One message, start to finish.**
"Walk me through what happens to one customer message in a digital bank's support inbox, from the moment it arrives to the moment the customer's problem is solved. Use three scenarios: a card lost abroad, a transfer that never arrived, and a disputed fee. At each step name who decides, what they can see and what they can do. Then ask me which step an automatic router would replace and what would change downstream."

**2. Which decision should a machine own?**
"List every decision a triage system in a bank inbox could own: routing, prioritising, replying, escalating, closing. For each one, state what would have to be true for a machine to own it safely. Then eliminate them one at a time, giving one concrete failure case for each elimination, until one decision is left. Ask me whether I agree before you move to the next."

## R: Risk. What does each wrong call cost, in rupees and in harm?

**3. How fraud reports are handled.**
"Explain how a retail bank handles a customer who reports a lost card or a payment they do not recognise: what the customer can lose for every hour of delay, what the bank can lose, and which customer protections apply to unauthorised electronic transactions in India. Cite the source of every regulatory claim so that I can open and check it."

**4. Where the cost model misleads.**
"A bank prices three things: re-routing a misrouted message, a person reading and routing a message, and a fraud message waiting in the wrong queue. Invent four concrete situations in which a decision taken purely on these three prices would be wrong. For each, name the cost or constraint the model leaves out and how I could measure it."

**5. Ranking the errors.**
"Rank these four errors in a bank inbox by the harm they do, and defend the ranking: a fraud report sent to the cards queue, a card question sent to the fraud desk, a chit-chat message sent to the charges queue, and a fee complaint handed to a person. Then tell me which assumption in your ranking is weakest, and what evidence would overturn it."

## I: Inputs. What is the data, where did it come from, what is missing?

**6. A European dataset for an Indian bank.**
"I have public banking queries from a European digital bank, labelled with 77 intents, and my client is an Indian digital bank. List ten ways its customers' messages could differ: payment systems, currency, code-mixing, spelling, length, channel. For each difference, invent one example message and tell me which of these queues it belongs to: FRAUD, CARDS, CHARGES, TRANSFERS, TOPUPS, ACCOUNT, CASH, or a person. Do not tell me how to fix the gap."

**7. What goes wrong in labelled intent data.**
"What problems usually appear in intent datasets labelled by crowd workers? For each problem, describe a check I could run with pandas, the output that would worry me, and what I would do about it. Do not run anything and do not guess what my data contains."

**8. Validation, test and field samples.**
"Explain the difference between a validation set, a test set and a field sample written by other people, using a bank inbox as the example. Then describe three ways a team can leak information from its test set into its choices without meaning to, and how each one would show up in a git history."

## A: Alternatives. List the options, then eliminate them one at a time with a number

**9. Ways to hand a message to a person.**
"List every way an automatic router could decide to hand a message to a person instead of choosing a queue, for example a confidence threshold, a separate out-of-scope class, keyword rules or a second model. For each, give one strength and one failure case in a bank inbox. Then help me eliminate options one at a time by asking me which measurement I would need to reject each."

**10. Intents or queues?**
"I can predict the 77 intents and add their probabilities up into the 7 queues, or I can train directly on the 7 queues. Do not tell me which is better. Design the experiment that would decide it: what I train, what I hold fixed, which numbers I record, and which result would favour each option."

**11. From simple to complex.**
"Describe the simplest possible way to route bank support messages, then three increasingly complex alternatives. For each step up, state what must improve, by how much, and on which measure, to justify the extra cost, time and risk. Finish by asking me where I would stop and why."

## G: Guardrails. When must the system refuse and hand over?

**12. Refusal rules.**
"Design the rules for when an automatic router in a bank must refuse to choose a queue and hand the message to a person. Give at least six trigger conditions, each with an invented example message and a way I could test that the rule fires."

**13. Messages that break routers.**
"Play two people: a customer who writes badly and a person who wants to trick the system. Write ten messages that would fool a keyword router or a text classifier in a bank inbox, using negation, two requests in one message, sarcasm, typos and Hinglish. Do not tell me how to fix them. For each, tell me what it exposes about a router."

## E: Evidence. Which result would change the decision?

**14. Testing the client's claims.**
"My client's letter makes three claims that nobody has checked. [Paste the three claims from the brief.] For each claim, list the evidence that would confirm it, the evidence that would refute it, and the exact quantity I should compute from my own data to decide. Do not guess the answer."

**15. Kill criteria before results.**
"Before I see any result, help me write three kill criteria: results that would make me refuse to ship my router to the bank. Tie each one to a client term from my brief, say on which data set it must be measured, and explain why it has to be written down before the results exist."
