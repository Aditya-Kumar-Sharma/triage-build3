# Source code

You write all of it. No model code is supplied. The layout below is a suggestion that keeps ownership clear; change it if you have a better reason, and record the reason in `docs/DECISIONS.md`.

| Module | Owner | What it must do | Serves |
|---|---|---|---|
| `data.py` | Data and Evaluation Owner | Load the sources, apply the official map, normalise text by the rule in your data audit, build and save the split with ids and a fixed seed, run the leak check | R1 |
| `keyword_router.py` | Baseline and Operating-Point Owner | Implement the client's router from `client/keyword_rules.csv` (ordered rules, first match wins, no match means HUMAN) and write a predictions file for any input file | R2 |
| `baseline.py` | Baseline and Operating-Point Owner | Train TF-IDF plus logistic regression, save the model, write queue probabilities and a predictions file at a given operating point | R2, R4 |
| `neural.py` | Neural Model Owner | Train a PyTorch text classifier, log train and validation loss every epoch, apply the stopping rule, save the best model and its vocabulary | R3, R4 |
| `predict.py` | Product and Field Owner | Route one message from the command line with a saved model and its operating point, without retraining; print the queue or HUMAN and the confidence; send empty or nonsense input to HUMAN | R7, D1 to D3 |
| `chart.py` (or similar) | Baseline and Operating-Point Owner | Regenerate the threshold trade-off chart from saved results with one command | R4, D5 |

## Rules for this folder

- Settings that change results (thresholds, any fraud rule, paths, seeds) live in one settings file, not scattered through the code.
- Every script that produces a number writes a predictions file in the format `client/accept.py` reads; the scorer, never your own code, produces the numbers you report.
- Fix every random seed and write it down.
- Never name a file after a Python standard library module, such as `keyword.py`, `random.py` or `json.py`: Python would import your file in its place and break libraries that depend on the original.
- Notebooks are welcome for exploring, but the pipeline must run from scripts, so that the README commands reproduce every result.
- Keep functions short enough that their owner can explain each line, because they will be asked to.

## Baseline workflow

Run these commands from the repository root after the fixed data splits exist:

```bash
python src/baseline.py sweep
```

The sweep trains and compares intent-based routing, summed queue probabilities, direct queue classification, optional out-of-scope training, and fraud-floor variants. It writes each candidate's predictions and scorer-generated result JSON under `results/val/baseline_sweep/` and a combined `summary.csv` there. Review at least three alternatives, select the variant, confidence threshold and (if needed) fraud floor using validation results, record the decision in `docs/DECISIONS.md`, and update the `baseline` section in `src/settings.json`.

Then run:

```bash
python src/baseline.py write-val
python src/chart.py
```

The training CSV must include `text`, `intent` and `queue`; validation must include `id`, `text` and `queue`. The supplied `src/data.py` produces these columns and the client intent map is checked during training. Empty messages are handed to `HUMAN`. Do not tune using the frozen test.
