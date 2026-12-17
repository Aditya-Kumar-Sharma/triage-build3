# Support Inbox Triage: final project document

Build 3, Cohort 2, IIT Gandhinagar PG Diploma in AI-ML and Agentic AI Engineering. The bank, its letter and every business figure are invented for teaching. Freshworks and Freshdesk are named only to make the scenario concrete.

This file explains **what we built, how we built it, how the data and files relate (ER diagram), and where everything lives (directory tree)**. Numbers marked `[fill: file]` are not measured yet: copy them from the named result file, never from memory.

---

## 1. The project in one page

**Problem.** An Indian digital bank receives about 40,000 support messages a week. Today a person reads every message (Rs 12 each, so Rs 12,000 per 1,000 messages) or a keyword router sends it to a queue and agents fix the mistakes.

**Task.** For every message choose one of seven queues (FRAUD, CARDS, CHARGES, TRANSFERS, TOPUPS, ACCOUNT, CASH) **or hand it to a person (HUMAN)**. A fraud message must never wait in a non-fraud queue, because only the fraud desk can freeze a card.

**Costs (invented for teaching).** Rs 12 when a person handles a message; Rs 40 when a message is routed to the wrong queue; Rs 2,000 extra when a fraud message waits in a non-fraud queue.

`cost per 1,000 = (40 x misroutes + 12 x handovers + 2000 x fraud_missed) / n x 1000`

**The bank's five terms (judged on a frozen test of 3,380 messages).**

| Term | Limit |
|---|---|
| Fraud messages auto-routed to a wrong queue | at most 4 of 240 |
| Out-of-scope messages auto-routed | at most 30 of 300 |
| Misroutes among auto-routed messages | at most 3% |
| Messages auto-routed | at least 70% |
| Cost per 1,000 messages | below Rs 12,000 |

**Deliverables.** A command that routes one message (`src/predict.py`), a proof table against the terms, and the evidence trail in the repository.

---

## 2. What we found so far (real numbers from our own runs)

All numbers below are from our runs on the real data, on **validation** (a guide, not the verdict). Files: `results/audit.txt`, `results/val/keyword.json`, `results/val/baseline.json`, `results/baseline_sweep.csv`.

### Data and fair test
| Fact | Value |
|---|---|
| Banking77 training file | 10,003 messages, 77 intents (queue totals match the brief) |
| Our split | train 7,997; validation 2,104 (2,004 banking + 100 out of scope); 80/20, seed 42, repeats kept on one side |
| Dropped | one text that appeared under two intents (2 rows), inside a single queue |
| Leak check | validation texts in training: 0; field-A texts in training: 0; "Leak check passed" |
| Frozen test overlap | 26 of 3,380 frozen texts (0.8%) also appear in raw training: a stated limitation |
| Message length (words) | shortest 2, median 10, 95th percentile 29, longest 79 |
| Audit finding | four of the five longest "messages" read like a bank's reply about verification, not a customer message |

### The bank's keyword router versus our baseline (validation, 2,104 messages: 160 fraud, 100 out of scope)
| System | Auto-routed | Misroutes among auto | Fraud missed | Out-of-scope auto | Cost per 1,000 | Terms passed |
|---|---|---|---|---|---|---|
| Keyword router | 74.6% | 23.1% (362 of 1,570) | 51 of 160 | 2 of 100 | Rs 58,407 | 2 of 5 |
| TF-IDF + logistic regression (threshold 0.45, fraud floor 0.2) | 87.7% (1,846) | 2.3% (42) | 1 of 160 | 8 of 100 | Rs 3,221 | 5 of 5 |
| PyTorch embedding model | [fill: results/val/neural.json] | | | | | |
| LSTM, BiLSTM + dense | [fill: results/val/lstm*.json] | | | | | |

- Fraud was 83% of the keyword router's cost: 51 fraud misses x Rs 2,000 = Rs 102,000 of Rs 122,888 in total.
- Our baseline costs about 94% less than the router and about 73% less than today's Rs 12,000. One fraud miss is Rs 2,000 of its Rs 6,776 total.
- The **fraud floor** did the work: at threshold 0.45, fraud misses fell from 5 to 1 and cost from Rs 7,025 to Rs 3,221.

### The four decision variants (baseline, best point of each, validation)
| Variant | Threshold | Fraud floor | Auto | Misroutes | Fraud missed | Out-of-scope auto | Cost per 1,000 |
|---|---|---|---|---|---|---|---|
| intent_top | 0.25 | 0 | 87.6% | 2.5% | 2 of 160 | 8 of 100 | Rs 4,259 |
| queue_sum | 0.675 | 0 | 75.2% | 1.2% | 1 of 160 | 3 of 100 | Rs 4,283 |
| queue_sum + oos_class | 0.65 | 0 | 77.0% | 1.2% | 1 of 160 | 3 of 100 | Rs 4,086 |
| **queue_sum + fraud floor (chosen)** | **0.45** | **0.2** | **87.7%** | **2.3%** | **1 of 160** | **8 of 100** | **Rs 3,221** |

### Caveats we state
1. The threshold was chosen on the same validation set, so Rs 3,221 is optimistic.
2. Out-of-scope at 8 of 100 sits on our own 8% margin; the frozen test has more out-of-scope messages (300 of 3,380).
3. The cost curve has a cliff at threshold 0.40 to 0.425 where one fraud message stops being missed (about Rs 951 per 1,000). The cheapest grid point (0.425, Rs 3,192) has 12 of 100 out-of-scope, so it was excluded.

### Still to measure
Frozen-test verdict for three systems; neural, LSTM and BiLSTM results; the cleaning experiment (`results/cleaning_experiment.md`); the classifier-family comparison (`results/algo_experiment.md`); field samples A and B and their labeller agreement; the one change from the 30-error read. [fill: each from its file]

---

## 3. Complete flow: what we did, in order

```mermaid
flowchart TD
    A[Frame the problem with TRIAGE: costs, risks, guardrails, kill criteria] --> B[Download and hash-check Banking77 and CLINC150]
    B --> C[Map 77 intents to 7 queues with the bank's official map]
    C --> D[Fixed leak-free split: 80/20, seed 42, repeats grouped]
    D --> E[Leak check and data audit, 50-message label read]
    E --> F[Reference 1: the bank's keyword router scored]
    F --> G[Reference 2: TF-IDF + logistic regression]
    G --> H[Sum intent probabilities by queue, sweep threshold and fraud floor on validation]
    H --> I[Neural models: EmbeddingBag, LSTM, BiLSTM + dense, each with its own threshold]
    D --> J[More approaches: cleaning modes, classifier families, word clouds]
    I --> K[Field samples A and B scored apart from the frozen test]
    H --> L[Error sheet: 30 confident misroutes tagged by hand, one change]
    K --> M[Freeze: one frozen-test run per system, logged, tag v1-freeze]
    L --> M
    M --> N[Present from the tag: demo steps D1 to D6]
    N --> O[Feedback log, top-up video, v2-improved]
```

### The runtime flow of one message (what `predict.py` does)

```mermaid
flowchart LR
    M[Message] --> G1{Empty or no letters?}
    G1 -- yes --> H[HUMAN]
    G1 -- no --> G2{Any word known to the model?}
    G2 -- no --> H
    G2 -- yes --> S[Saved model: clean, TF-IDF or embedding, 77 intent probabilities]
    S --> Q[Sum into queue probabilities: Q = P x M]
    Q --> T{Confidence at least threshold? Not out of scope?}
    T -- no --> H
    T -- yes --> F{FRAUD probability at least floor but another queue chosen?}
    F -- yes --> H
    F -- no --> R[Queue and confidence]
    C[config/settings.json] -.-> T
    C -.-> F
```

Any error in this flow also returns HUMAN, so the helpdesk command never crashes.

---

## 4. How we did it, step by step

| # | Step | What and why | Command / file | Owner |
|---|---|---|---|---|
| 1 | Frame | PRD written letter by letter with TRIAGE; kill criteria written before results | `docs/PRD.md` | M4 |
| 2 | Data | Original sources only (licences clear); files hash-checked against the bank's copy | `python client/build_data.py` | M1 |
| 3 | Split | Stratified by intent, seed 42, grouped by normalised text so repeats stay together; conflicting texts dropped; 100 out-of-scope messages added to validation | `python src/data.py split` | M1 |
| 4 | Leak check | Bank's own normalisation; no validation or field text in training | `python client/accept.py leaks ...` | M1 |
| 5 | Audit | Counts, lengths, repeats, overlaps; 50-message read; word clouds | `data.py audit`, `sample50`, `wordcloud_report.py` | M1 |
| 6 | Keyword router | Ordered regex rules, first match wins, no match gives HUMAN | `python src/keyword_router.py ...` | M2 |
| 7 | Baseline | TF-IDF (words and pairs, sublinear tf, up to 40,000 features) + multinomial logistic regression (C = 10) | `python src/baseline.py train` | M2 |
| 8 | Decision rule | `Q = P @ M` sums intent probabilities into queues; four variants compared | `python src/baseline.py sweep` | M2 |
| 9 | Operating point | Threshold 0.05 to 0.975 and fraud floors swept on validation only; cheapest point inside our margins | `config/settings.json` | M2 |
| 10 | Pickles and scoring pipeline | TF-IDF, classifier and a clean-TF-IDF-classifier Pipeline saved as pickle files; scoring only transforms, never refits | `src/score_pipeline.py` | M2 |
| 11 | Per-class metrics | Precision, recall (strict and safe), F1, FRAUD recall, confusion matrix | `src/report.py` | M1 |
| 12 | More approaches | Six cleaning modes; logistic regression at three C values, naive Bayes, calibrated SVM | `python src/experiments.py clean / algos` | M2 |
| 13 | Neural | EmbeddingBag mean + dropout + linear; early stopping (patience 4), best epoch kept | `python src/neural.py train` | M3 |
| 14 | Sequence models | LSTM and BiLSTM + dense layers on packed sequences; optional GloVe and BERT tokenizer | `python src/neural_seq.py train --name lstm` | M3 |
| 15 | Field samples | A: 360 messages by other writers. B: our own, double-labelled, kappa measured | `python src/field.py score` | M4 |
| 16 | Error sheet | 30 most confident validation misroutes, tagged by cause by two people, priced in rupees, one change | `python src/baseline.py errors` | M1, M2 |
| 17 | Predict command | One message in; queue or HUMAN with confidence; bad input gives HUMAN | `python src/predict.py "..."` | M4 |
| 18 | Freeze | Commit, one official frozen-test run per system, logged with the commit hash, tag `v1-freeze` | `python client/accept.py test ...` | M1 |

### How the decision works (the one idea to remember)
1. The model gives 77 intent probabilities `P`.
2. `M` is a 0/1 matrix mapping each intent to its queue, so `Q = P @ M` gives queue probabilities.
3. Auto-route if the best queue's probability is at least the **threshold**; otherwise HUMAN.
4. **Fraud floor:** if FRAUD's probability is at least the floor and we did not choose FRAUD, hand to a person.
5. Our own margin targets are stricter than the bank's limits (fraud at most 75% of the client's rate, out-of-scope at most 8%, misroutes at most 2.5%, auto at least 72%) because the frozen test is different data.

### The stopping rule (neural models)
At most 40 epochs; after each epoch compute validation loss; keep the weights of the epoch with the lowest validation loss; stop after 4 epochs without improvement. Written before training; the epoch it stopped at is in `results/neural_train_summary.json` [fill].

---

## 5. ER diagram: how the data and files relate

```mermaid
erDiagram
    QUEUE ||--o{ INTENT : "official map groups"
    INTENT ||--o{ MESSAGE : "labels"
    QUEUE ||--o{ MESSAGE : "gold queue"
    DATASET ||--o{ MESSAGE : "contains"
    MESSAGE ||--o{ PREDICTION : "is routed by"
    MODEL ||--o{ PREDICTION : "produces"
    SETTINGS ||--|| MODEL : "operating point of"
    PREDICTION }o--|| SCORE : "scored by accept.py"
    MODEL ||--o{ FILE_ARTIFACT : "saved as"
    SCORE ||--o{ ERROR_ROW : "misroutes read by hand"

    QUEUE {
        string name PK "FRAUD CARDS CHARGES TRANSFERS TOPUPS ACCOUNT CASH"
    }
    INTENT {
        string intent PK "one of 77, plus out_of_scope"
        string queue FK
    }
    DATASET {
        string name PK "train val frozen_test field_a field_b oos_val oos_train"
        string file
        string role "train, tune, judge, or field check"
    }
    MESSAGE {
        string id PK "TR VA T A B prefixes"
        string text
        string intent FK
        string queue FK "includes OUT_OF_SCOPE"
        string dataset FK
    }
    MODEL {
        string system PK "keyword baseline neural lstm lstm_dense"
        string algo "regex, logistic regression, embedding bag, LSTM"
        string clean "none stop stem lemma"
    }
    SETTINGS {
        string system PK
        float threshold
        float fraud_floor
        string variant "intent_top queue_sum"
    }
    PREDICTION {
        string id FK
        string queue "a queue or HUMAN"
        float confidence
        string system FK
    }
    SCORE {
        string system FK
        string dataset FK
        int auto
        int misroutes
        int fraud_missed
        int oos_auto
        float cost_per_1000
        bool all_terms_pass
    }
    FILE_ARTIFACT {
        string path PK "joblib, pkl, pt, vocab json, meta json"
        string system FK
    }
    ERROR_ROW {
        string id FK
        string cause_tag "label_noise, two_queues, unseen_word, ..."
        string note
        string reviewer
    }
```

### File schemas (columns)
| File | Columns |
|---|---|
| `data/splits/train.csv`, `val.csv`, `data/frozen_test.csv`, `data/field_a.csv` | `id, text, queue, intent` (frozen test and field A also carry `source`) |
| `data/field_b.csv` | `id, text, label_1, label_2, queue` |
| any predictions file (`results/val/*.csv`) | `id, queue, confidence` |
| `results/val/<system>.json` | `n, auto, mis, fraud, fraud_missed, oos, oos_auto, humans, cost, terms, all_terms_pass, commit` |
| `results/<system>_sweep.csv` | `variant, threshold, fraud_floor, auto_share, misroute_rate, fraud_missed, fraud, oos_auto, oos, cost, mis, auto` |
| `results/val/<system>_per_class.csv` | `queue, gold, routed_correct, handed_to_human, routed_wrong, recall_strict, recall_safe, precision, f1, routed_to_queue` |
| `results/neural_loss.csv` | `epoch, train_loss, val_loss, val_acc, best_so_far` |
| `docs/ERROR_SHEET.csv` | `id, text, gold_queue, predicted_queue, confidence, cause_tag, note, reviewer` |
| `results/test_runs.log` (tab separated) | `time_ist, commit, tree, name, pred_sha256, auto, misroutes, fraud_missed, oos_auto, cost_per_1000, all_terms` |

---

## 6. Project structure (directory tree)

`[run]` marks files created when you run the code (not in the zip). `[hand]` marks files filled in by people.

```
triage-build3/
├── README.md                    project front page: run steps, verdict table [hand], limitations
├── FINAL.md                     this document
├── RUNBOOK.md                   day-by-day catch-up guide
├── GITHUB_SETUP.md              repository, branches and pull-request setup
├── COMMIT_PLAN.md               who commits which file on which branch
├── reproduce.sh                 rebuilds every result from scratch
├── setup.sh                     installs CPU-only PyTorch and the libraries
├── requirements.txt             numpy, pandas, scikit-learn, matplotlib
├── requirements-extra.txt       optional: nltk, wordcloud, transformers, GloVe notes
├── .gitignore                   data/raw, caches, .env, snapshot.md
├── .github/
│   ├── pull_request_template.md what changed, which number moved, reviewer
│   └── workflows/pm-review.yml  daily strict PM review (GitHub Action)
├── client/                      the bank's files, never edited
│   ├── accept.py                the bank's scorer: score, test, leaks, agree
│   ├── build_data.py            downloads and hash-checks data, builds frozen test
│   ├── intent_to_queue.csv      official map of 77 intents to 7 queues
│   ├── keyword_rules.csv        the bank's current keyword router
│   ├── field_a_map.csv          map for field sample A
│   └── queues.md                queue definitions and rules
├── config/
│   └── settings.json            seeds, thresholds, fraud floors, model settings
├── data/
│   ├── raw/                     [run] downloaded sources (not committed)
│   ├── frozen_test.csv          [run] 3,380 messages, sealed
│   ├── field_a.csv              [run] 360 messages
│   ├── field_b.csv              [hand] our own messages, double-labelled
│   ├── oos_val.csv, oos_train.csv   [run] out-of-scope messages
│   └── splits/
│       ├── train.csv            [run] 7,997 rows
│       └── val.csv              [run] 2,104 rows
├── src/
│   ├── data.py                  split, audit, 50-message sample (M1)
│   ├── report.py                per-class precision, recall, F1, FRAUD recall (M1)
│   ├── wordcloud_report.py      word clouds and top words per queue (M1)
│   ├── keyword_router.py        the bank's keyword router (M2)
│   ├── clean.py                 stop words, stemming, lemmatising modes (M2)
│   ├── baseline.py              TF-IDF + classifier, sweep, pickles, error sheet (M2)
│   ├── score_pipeline.py        pickle-based scoring pipeline (M2)
│   ├── experiments.py           cleaning and classifier-family comparisons (M2)
│   ├── chart.py                 threshold trade-off charts (M2)
│   ├── tokens.py                tokenizer and vocabulary for the neural model (M3)
│   ├── neural.py                EmbeddingBag model with early stopping (M3)
│   ├── neural_seq.py            LSTM and BiLSTM + dense models (M3)
│   ├── predict.py               one message in, queue or HUMAN out (M4)
│   ├── field.py                 field sample checks, agreement, scoring (M4)
│   └── compare.py               three-system comparison table (M4)
├── models/                      [run] saved models
│   ├── baseline_v1.joblib, baseline_oos_v1.joblib
│   ├── baseline_v1_tfidf.pkl, baseline_v1_logreg.pkl, baseline_v1_pipeline.pkl, baseline_v1_meta.json
│   ├── neural_v1.pt, neural_v1_vocab.json
│   └── lstm_v1.pt, lstm_dense_v1.pt (+ vocab json)
├── results/                     [run] every number comes from here
│   ├── audit.txt, wordclouds.png, top_words_per_queue.csv
│   ├── baseline_sweep.csv, baseline_alternatives.csv, dec001_numbers.md, baseline_tradeoff.png
│   ├── neural_loss.csv/.png, neural_sweep.csv, neural_tradeoff.png, neural_train_summary.json
│   ├── cleaning_experiment.md, algo_experiment.md, comparison_val.md
│   ├── val/                     keyword.*, baseline.*, neural.*, lstm*.*, *_per_class.*, *_confusion.csv
│   ├── field/                   a_<system>.*, b_<system>.*, summary.md, b_agreement.txt
│   ├── final/                   frozen-test predictions and official JSON per system
│   └── test_runs.log            every frozen-test run with its commit hash
├── docs/
│   ├── PRD.md                   product requirements with TRIAGE
│   ├── DATA_AUDIT.md            data audit
│   ├── DECISIONS.md             DEC-001 to DEC-004 (and the one change)
│   ├── ERROR_SHEET.csv          [run + hand] 30 misroutes with cause tags
│   ├── ERROR_TAGS.md            the cause tags
│   ├── CONTRIBUTIONS.md         who did what [hand]
│   ├── FEEDBACK_LOG.md          presentation feedback [hand]
│   ├── FIELD_B_GUIDE.md         how to collect and label field sample B
│   ├── VIDEO_SCRIPT.md          main video script
│   ├── APPROACHES.md            guide's notes mapped to code
│   ├── CODE_WALKTHROUGH.md      every .py file explained
│   ├── RUN_ORDER.md             every command in order
│   └── label_read_50.csv        [run + hand] the 50-message read
├── notebooks/
│   └── day1_3_walkthrough.ipynb exploration notebook (reads result files)
├── prompts/                     exploration, prompt guide, strict PM and evaluator prompts
├── tools/
│   ├── pm_review.py, snapshot.py   supplied PM and evidence tools
│   └── add_new_settings.py      adds new settings keys without overwriting yours
├── ai/                          one file per significant AI chat [hand]
└── video/                       main.mp4 and topup.mp4 [hand]
```

---

## 7. Team, branches and how work reached `main`

| Role | Owns |
|---|---|
| M1 Data and Evaluation | `data.py`, `report.py`, `wordcloud_report.py`, split, leak check, data audit, frozen-test runs |
| M2 Baseline and Operating Point | `keyword_router.py`, `clean.py`, `baseline.py`, `score_pipeline.py`, `experiments.py`, `chart.py`, threshold and fraud rule |
| M3 Neural Model | `tokens.py`, `neural.py`, `neural_seq.py`, loss logs, stopping rule |
| M4 Product and Field | `PRD.md`, `predict.py`, `field.py`, `compare.py`, field sample B, README verdict |

```mermaid
flowchart LR
    B1[m1-data-split] --> S[staging]
    B2[m2-baseline] --> S
    B3[m3-neural] --> S
    B4[m4-product-field] --> S
    S -- release PR at a gate --> MAIN[main]
    MAIN --> TAG[tag v1-freeze]
```

Rules: every change goes through a pull request approved by a teammate; nobody merges their own; merge with "Create a merge commit", never "Squash", so each member's commits stay visible. Marks are individual and read from each member's own commits.

---

## 8. Decisions (full entries in `docs/DECISIONS.md`)

| ID | Decision | Status |
|---|---|---|
| DEC-001 | Split rules: group by normalised text, stratify by intent, drop conflicts; frozen-test overlap stated | filled with real numbers |
| DEC-002 | Baseline operating point: queue_sum + fraud floor 0.2 at threshold 0.45, with the other three variants eliminated by number | filled with real numbers |
| DEC-003 | Neural model, stopping rule and its own threshold | [fill: results/dec003_numbers.md] |
| DEC-004 | Text cleaning, classifier families and sequence models | [fill: results/cleaning_experiment.md, algo_experiment.md, lstm*.json] |
| next | The one change from the 30-error read, with before and after | [fill] |

---

## 9. How to run it

`bash setup.sh`, then `bash reproduce.sh`; or follow `docs/RUN_ORDER.md` command by command. Scripts that need arguments must be run in the terminal, not with an editor's play button. The frozen test is run once per system, only at the freeze, after committing: `python client/accept.py test --pred results/final/<system>.csv --name <system>`.

---

## 10. Limitations (state these first)

1. The data is from a European digital bank; an Indian bank's customers use UPI, KYC, rupee amounts and Hinglish that the data lacks. Field sample B is small and tests this gap.
2. Banking77 labels are imperfect; no model can honestly reach 100%.
3. Validation numbers are optimistic because the threshold was chosen on them; the frozen test is the verdict.
4. 26 frozen-test texts (0.8%) also appear in raw training.
5. The neural models are shallow bag-of-words and LSTM models; pretrained embeddings and BERT were not tested unless a result file says so.
6. The neural and LSTM code was written without being run by its drafter; any first-run fix is recorded in its pull request.
7. All business figures are invented for teaching.

## 11. Open items checklist

- [ ] Frozen-test verdict for three systems and tag `v1-freeze`
- [ ] Neural, LSTM and BiLSTM results; DEC-003 and DEC-004 filled
- [ ] Field samples A and B scored; agreement figure
- [ ] 50-message read and the 30 error tags filled by hand; the one change recorded
- [ ] README verdict table, limitations, video chapter times, team table
- [ ] Main video, top-up video, feedback log, `v2-improved`

## 12. Data sources and licences

- Banking77: Casanueva et al. (2020), "Efficient Intent Detection with Dual Sentence Encoders", PolyAI. CC BY 4.0.
- CLINC150: Larson et al. (2019), "An Evaluation Dataset for Intent Classification and Out-of-Scope Prediction", EMNLP. CC BY 3.0.
- Label errors in Banking77: Ying and Thomas (2022), cited for the label-noise caveat.
- Field sample B: messages written for this project by people outside the team, with personal details removed.
