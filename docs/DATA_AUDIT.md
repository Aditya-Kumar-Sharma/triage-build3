TEMPLATE: delete this line when you fill this file.

# Data audit

Owner: <Data and Evaluation Owner>. Due at the Stage 1 gate, Mon 7 Dec, 23:59 IST.

Answer every question below with a number, a table or a short quote from the data, and name the script that produced it. A question you cannot answer yet stays visible with "open" and a date. Nothing here should be guessed.

## 1. Sources and licences

| Source | Link you downloaded from | Licence | Rows you received | What the licence lets you do | How you will cite it |
|---|---|---|---|---|---|
| Banking77 train | | | | | |
| Banking77 test | | | | | |
| CLINC150 | | | | | |

- Did `client/build_data.py` report that every file matches the client's copy?
- Copies of these datasets exist on other sites. Why does the source you use matter?

## 2. Counts and balance

- How many training messages does each intent have, and each queue once the official map is applied? Show the smallest and largest five intents.
- How does the queue mix of the training data compare with the frozen test? Why might the two differ?
- Which queue is smallest, and what does a small queue usually do to a model's errors on it?

## 3. Message length

- What are the shortest, median, 95th percentile and longest message lengths in words?
- Read the five longest and the five shortest messages. What will your system do with each kind, and with an empty message?

## 4. Repeats and conflicts

- How do you normalise text before comparing messages (case, punctuation, spaces)? Write the rule down.
- After normalising, how many training messages repeat? Does any text appear with two different intents?
- What do you do with repeats and conflicts (keep, drop, merge), and why? Record the decision in `docs/DECISIONS.md`.

## 5. Overlaps between sets

- Paste the output of `python client/accept.py leaks --train data/splits/train.csv --val data/splits/val.csv`.
- How did you build the split: fraction, stratification, seed, and how repeats were kept on one side?
- Does any training text also appear in the frozen test? If so, what will you do about it, and how will you report it?

## 6. A 50-message read for label quality

- Draw 50 training messages at random with a fixed seed (record the seed). Two members each mark every message as agree, disagree or unsure with its label, using `client/queues.md` and the map.
- What share do you disagree with? Where do the disagreements cluster?
- If some labels are wrong, what is the most accuracy any model could honestly show, and what does that tell you about a vendor quoting a single accuracy figure?

## 7. What the data lacks for an Indian bank

- List the words, payment systems, currency, languages and kinds of request an Indian customer would use that the training data does not contain. Count how often a few of them appear in training.
- How will field sample B test this gap, and what result would worry you?

## 8. Decisions taken from this audit

| Decision | Entry in `docs/DECISIONS.md` | Owner |
|---|---|---|
| | | |
