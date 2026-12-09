# Results

Every number you report comes from a file in this folder, written by `client/accept.py`. Never edit these files by hand; your git history shows every change.

| Path | Written by | What it holds |
|---|---|---|
| `val/<system>.csv` | your code | Predictions on your validation split (`id,queue`, optional `confidence`) |
| `val/<system>.json` | `accept.py score --out` | The client terms for that system on validation |
| `field/a_<system>.csv`, `field/b_<system>.csv` | your code | Predictions on field samples A and B |
| `field/a_<system>.json`, `field/b_<system>.json` | `accept.py score --out` | The terms on the field samples, reported apart from the frozen test |
| `final/<system>.csv` | your code | Predictions on the frozen test |
| `final/<system>.json` | `accept.py test` | The official frozen-test result, with the commit hash |
| `test_runs.log` | `accept.py test` | Every frozen-test run ever made in this repository, with time, commit and result |

## Naming

Use one short name per system and keep it everywhere: `keyword`, `baseline`, `neural`, and a suffix for a variant, such as `baseline_v2`. The same name appears in the predictions file, the JSON file, the decision log and the README.

Charts and logs follow the same names. Put `loss` in the name of the loss log and the loss curve (for example `results/neural_loss.csv` and `results/neural_loss.png`) and `tradeoff` in the name of each threshold chart (for example `results/baseline_tradeoff.png`). The daily PM check looks for those words.

## The test run log

`test_runs.log` is appended, never rewritten. Commit before every frozen-test run so that each line points to real code. A log that shows many runs, or runs before Thursday 10 Dec, tells a reader that the test was used for tuning.
