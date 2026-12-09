# <Product name>: support inbox triage for an Indian digital bank

<One paragraph, three sentences at most. Who uses this, what it decides for every message, and what it saves the bank, in the client's money. Write it last, when you have the numbers.>

Build 3, Cohort 2, IIT Gandhinagar PG Diploma in AI-ML and Agentic AI Engineering. The client and every business figure are invented for teaching. Freshworks and Freshdesk are named to make the scenario concrete; Freshworks did not supply this project or its data.

## Verdict on the frozen test

Frozen-test runs at tag `<v1-freeze>`, commit `<hash>`, written by `client/accept.py test`. Copy the numbers from `results/final/*.json`; never type them from memory.

| System | Fraud missed (of 240), limit 4 | Out-of-scope auto-routed (of 300), limit 30 | Misroutes among auto-routed, limit 3% | Auto-routed, at least 70% | Cost per 1,000, below Rs 12,000 | Verdict |
|---|---|---|---|---|---|---|
| Keyword router (the client's) | | | | | | |
| TF-IDF plus logistic regression | | | | | | |
| PyTorch model | | | | | | |

<One sentence: which system you recommend the bank ships, and the single number that decides it.>

## How to run it

```
bash setup.sh                     # CPU-only PyTorch and the libraries
python client/build_data.py       # downloads and checks the data; builds the frozen test
<command>                         # route one message with the saved model, no training
<command>                         # reproduce every result file from scratch
<command>                         # regenerate the threshold trade-off chart
```

<State how long each command takes on a 2-core Codespace. A stranger should be able to clone and run this in under five minutes.>

## Architecture

<Replace this paragraph with your own diagram, as an image in `docs/` or a Mermaid block: every component from an incoming message to a queue or a person, the saved models, the settings file and the scorer. Then explain in two or three sentences how a message flows through it.>

## Decisions that shaped the system

| Decision | Alternatives eliminated, with numbers | Entry |
|---|---|---|
| <operating point for the baseline> | | `docs/DECISIONS.md` DEC-00n |
| <operating point for the neural model> | | |
| <the one change from the error sheet> | | |

**Stopping rule for the neural model:** <the rule, and the epoch where it stopped>.

## Field samples

| Sample | What it is | Result | Evidence |
|---|---|---|---|
| A | 360 banking and card messages written for another dataset | | `results/field/` |
| B | <n> messages written by people outside the team; labeller agreement <x>% (kappa <y>) | | `results/field/` |

<Two sentences: what the field samples say about the client's third claim.>

## Known limitations

- <Each limitation in one line, with the evidence or the reason you could not test it.>

## Team and roles

| Member | GitHub | Role | Main video chapter |
|---|---|---|---|
| | | Data and Evaluation Owner | |
| | | Baseline and Operating-Point Owner | |
| | | Neural Model Owner | |
| | | Product and Field Owner | |

Who did what, with pull request numbers: `docs/CONTRIBUTIONS.md`.

## Videos

Main video, `video/main.mp4`, <length>. Chapters: <mm:ss member, part>; <...>.

Top-up video, `video/topup.mp4`, <length>. Changes shown, each with its commits: <change: commit hashes>; <...>.

## How we used AI

<Three or four sentences: which tools, for what, what you rejected, and where the chats are kept (`ai/`).>

## Data sources and licences

- Banking77: Casanueva et al. (2020), "Efficient Intent Detection with Dual Sentence Encoders", PolyAI. CC BY 4.0. https://github.com/PolyAI-LDN/task-specific-datasets
- CLINC150: Larson et al. (2019), "An Evaluation Dataset for Intent Classification and Out-of-Scope Prediction", EMNLP. CC BY 3.0. https://github.com/clinc/oos-eval
- Field sample B: messages written for this project by people outside the team, with personal details removed.

The files in `client/` come from the client and are used unchanged.
