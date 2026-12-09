# Files supplied by the client

Everything in this folder comes from the bank and is used exactly as supplied. Do not edit any file here. If you think a file is wrong, raise a change request (below) and keep scoring with the official version until the client answers.

| File | What it holds |
|---|---|
| `queues.md` | The bank's seven queues, what belongs in each, and the two labels the scorer uses besides them |
| `intent_to_queue.csv` | The official map from the 77 Banking77 intents to the seven queues |
| `field_a_map.csv` | The map used to build field sample A from 12 CLINC150 banking and card intents |
| `keyword_rules.csv` | The bank's current keyword router: ordered rules, first match wins, no match means HUMAN |
| `build_data.py` | Downloads the public sources, checks them, and builds `data/frozen_test.csv`, `data/field_a.csv`, `data/oos_val.csv` and `data/oos_train.csv` |
| `accept.py` | The acceptance scorer the bank will use on your system |

Both scripts use the Python standard library only. Run them from the repository root.

## Commands

```
python client/build_data.py
python client/accept.py leaks --train data/splits/train.csv --val data/splits/val.csv
python client/accept.py score --gold data/splits/val.csv --pred results/val/<system>.csv --out results/val/<system>.json
python client/accept.py score --gold data/field_a.csv --pred results/field/a_<system>.csv --out results/field/a_<system>.json
python client/accept.py agree --file data/field_b.csv
python client/accept.py test --pred results/final/<system>.csv --name <system>
```

A predictions file is a CSV with the columns `id,queue`. An extra `confidence` column is allowed and ignored. Every `queue` value is one of the seven queues or `HUMAN`, which means "hand this message to a person". The scorer refuses a file with a missing id, an unknown id or an unknown queue.

`test` is different from `score`. It checks that `data/frozen_test.csv` is the client's copy, scores it, saves `results/final/<system>.json`, and appends the run with your commit hash to `results/test_runs.log`. It also prints how many frozen-test runs your repository has on record. Commit before you run it, or the run cannot be traced to a commit.

## Change requests

The bank's wish list asks which intents should be split, merged or moved between queues. To propose a change, open a GitHub issue with the label `change-request` and give:

1. The intent and its current queue.
2. The queue you propose.
3. Three example messages from the training data, by row, that show the problem.
4. What the change would do in the client's money, using the cost model in the brief.

Scoring always uses the official map. A change request is evidence of thinking about the client's operation; it never changes your numbers.
