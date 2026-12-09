# Using AI well in Build 3

You may use any AI tool, openly, all week. The build is designed so that AI can speed you up without being able to finish it for you. This guide shows five ways to use a chat model that make you stronger, and the one rule that keeps the work yours.

## The explain-back rule

Whoever merges a change explains it unaided: every line, every number, every choice. If you cannot explain a line without the chat open, you do not merge it yet. The reviewer of a pull request checks this by asking one question about the change before approving it. The same questions come back at the presentation and in interviews, where no chat is open.

## Five patterns, each with a weak and a strong prompt

### 1. Tutor: learn a concept you need today

Weak: "Explain TF-IDF."

Strong: "I understand word counts and a softmax classifier. Explain TF-IDF using these three short bank messages: [paste three]. Compute the weight of two words by hand, show every step, then ask me two questions to check that I understood. Do not write code."

The strong version ties the concept to your data, makes the model show the arithmetic, and tests you before you move on.

### 2. Reviewer: find problems in work you wrote

Weak: "Is my code good?"

Strong: "Review this function as a strict senior engineer would. List bugs, any way test information could leak into training, and unclear names, ranked by severity, with line numbers. Do not rewrite the function. [paste the function]"

You stay the author. The model only points.

### 3. Rubber duck: debug by explaining

Weak: "Fix this error."

Strong: "I will explain my training loop one step at a time. After each step, tell me whether my explanation matches the code. Stop me at the first mismatch and ask me a question about it. Do not give me the fix."

Most bugs surface while you explain. This pattern also prepares you for the in-class drill, where no AI is allowed.

### 4. Adversary: attack a decision before the client does

Weak: "Is our model good enough?"

Strong: "Below is a decision from our log, with the numbers behind it. [paste the entry and the results file] Attack it as the bank's head of risk would. Find the weakest assumption, the question we cannot answer yet, and the experiment that would break our conclusion."

### 5. Test writer: find the cases your system must survive

Weak: "Write tests."

Strong: "Write twelve input messages that our router must hand to a person under the guardrails in our PRD, with the reason for each. [paste the guardrails section] Include an empty string, emoji only, two requests in one message, a message in Hinglish and a message that is not about banking. Do not write or change our predict function."

If the model also writes test code, the explain-back rule applies to every line of it.

## What to keep in ai/

Keep every chat that shaped a decision or produced code you merged. One file per chat, named `ai/YYYY-MM-DD_member_topic.md`, holding:

- who ran it, the tool and model, and the purpose in one line;
- the prompts you sent, and either the full export or a faithful summary of the answers;
- what you used, what you rejected and why;
- what you verified, and how.

Never paste an API key, the frozen test labels, or personal details from field sample B into any chat.

## What AI cannot do for you in this build

| Part of the build | Why it has to be yours |
|---|---|
| Your numbers | Every number you show must come from your own runs, saved by the scorer, tied to a commit in your history |
| Field sample B | The messages come from real people outside your team, and two of you label them independently |
| Reading 30 errors | You tag each misroute by its cause and choose the one change that the tags justify |
| The in-class drill | It is AI-free by design |
| Thursday's project viva and the presentation questions | Questions probe your decisions, your trade-offs and your limitations |
| The live demo | The people assessing it type their own messages into your system |

## Lines not to cross

- Do not paste frozen test messages or labels into a chat to choose a threshold, a rule or a model. That is tuning on the test, and every number you report afterwards loses its meaning.
- Do not present analysis of numbers you did not produce.
- Do not merge code that a teammate has not reviewed.
