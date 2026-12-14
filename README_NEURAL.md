# Neural Model Owner — Build 3

Copy the contents of this archive into your existing repo-starter directory. Do not replace the client files or team splits. Run all commands from the repository root. Python 3.10+; install `pip install torch matplotlib` in your virtual environment (in addition to starter requirements).

## Train

```sh
python client/build_data.py
# Obtain data/splits/train.csv and val.csv from Data Owner first.
python src/neural.py train
```

Training expects id,text,intent,queue columns, Banking77 only in train and Banking77 plus OOS in validation. OOS rows are excluded from cross-entropy because the model has 77 outputs, but included in operating-point selection. CPU deterministic training, seed 42. Restore lowest validation loss; stop after five epochs without improvement. Thresholds are chosen using official scorer metrics on validation, not field or test. If no point passes, the fallback prioritizes fewer fraud and OOS misroutes; a failing model is not approved for deployment.

## Predict and regenerate charts

```sh
python src/neural.py predict --text "My card was stolen"
python src/neural.py predict --text ""
python src/neural.py chart
```

Confidence is the maximum queue probability, not calibrated certainty. HUMAN can result from unknown vocabulary, low confidence or fraud risk. Nonsense made from known words may still pass; inspect and document this limitation.

## Experiments

Copy neural_settings.json to a new file; change one setting (e.g. bigrams=true, embedding_dim=128, architecture=mlp or lstm). Keep results separate:

```sh
python src/neural.py train --config experiment.json --output results/experiments/e2 --model models/e2.pt
```

Compare official JSON results and choose using validation only. Save the chosen model and JSON sidecar together. Record alternatives and numbers in docs/DECISIONS.md. Review actual validation errors manually; the generated error candidates are not human-reviewed labels. Coordinate the 30-error requirement with teammates.

## Field samples (after selecting model)

```sh
python src/neural.py evaluate --input data/field_a.csv --output results/field/neural_a
python src/neural.py evaluate --input data/field_b.csv --output results/field/neural_b
python client/accept.py agree --file data/field_b.csv
```

## Frozen test (Data Owner only, at agreed freeze)

```sh
python src/neural.py evaluate --input data/frozen_test.csv --output results/final/neural --predictions-only
python client/accept.py test --pred results/final/neural.csv --name neural
```

Follow the brief's tag and run-log discipline. Do not tune on field or frozen test.

## Integration

Product Owner can import `predict_rows` from `src.neural` and pass `[{'id':'single','text':message}]` and model path. Returns id, queue, confidence and reason. No retraining. Model sidecar contains tokenizer settings, vocabulary, label order, official mapping and operating point.

## Outputs

`results/val/neural.json` official score; `neural.csv` predictions; `neural_probabilities.csv` seven queue probabilities; `neural_loss.csv/png` learning curves; `neural_thresholds.csv/png` operating points; `neural_error_candidates.csv` if auto-misroutes exist. `models/neural_model.pt/json` saved weights and metadata. No real performance claims until run on team data. Keep AI usage record and explain all code you merge.
