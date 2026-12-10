"""Train, compare, and run TF-IDF + logistic-regression routing baselines.

Run from repo-starter:
    python src/baseline.py train
    python src/baseline.py sweep
    python src/baseline.py write-val
    python src/baseline.py predict --input some_messages.csv --out predictions.csv
"""

import argparse
import csv
import json
import math
import subprocess
import sys
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline


ROOT = Path(__file__).resolve().parents[1]
SETTINGS_PATH = ROOT / "src/settings.json"
MODEL_PATHS = {
    "intent": ROOT / "models/baseline_intent.joblib",
    "intent_oos": ROOT / "models/baseline_intent_oos.joblib",
    "queue": ROOT / "models/baseline_queue.joblib",
    "queue_oos": ROOT / "models/baseline_queue_oos.joblib",
}
QUEUES = ["FRAUD", "CARDS", "CHARGES", "TRANSFERS", "TOPUPS", "ACCOUNT", "CASH"]
OOS = "OUT_OF_SCOPE"
HUMAN = "HUMAN"
OOS_INTENT = "out_of_scope"
VARIANT_MODEL = {
    "intent_top": "intent",
    "queue_sum": "intent",
    "queue_sum_fraud": "intent",
    "queue_sum_oos": "intent_oos",
    "direct_queue": "queue",
    "direct_queue_oos": "queue_oos",
}


def read_csv(path, required):
    with path.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames or not set(required).issubset(reader.fieldnames):
            raise ValueError(f"{path} must contain columns: {', '.join(required)}")
        rows = list(reader)
    if not rows:
        raise ValueError(f"{path} contains no rows")
    return rows


def load_settings():
    if not SETTINGS_PATH.is_file():
        raise ValueError(f"Settings file is missing: {SETTINGS_PATH}")
    settings = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
    settings.setdefault("seed", 42)
    settings.setdefault("vectorizer", {})
    settings["vectorizer"].setdefault("ngram_range", [1, 2])
    settings["vectorizer"].setdefault("max_features", 50000)
    settings["vectorizer"].setdefault("sublinear_tf", True)
    settings.setdefault("logistic_regression", {})
    settings["logistic_regression"].setdefault("C", 1.0)
    settings["logistic_regression"].setdefault("max_iter", 2000)
    settings.setdefault("baseline", {})
    settings["baseline"].setdefault("variant", "queue_sum")
    settings["baseline"].setdefault("threshold", settings.pop("baseline_threshold", 0.0))
    settings["baseline"].setdefault("fraud_floor", 0.0)

    baseline = settings["baseline"]
    if baseline["variant"] not in VARIANT_MODEL:
        raise ValueError(f"Unknown baseline variant: {baseline['variant']!r}")
    for key in ("threshold", "fraud_floor"):
        value = baseline.get(key)
        if not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 1:
            raise ValueError(f"baseline.{key} must be a number between 0 and 1")
    return settings


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def display_path(path):
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def intent_mapping():
    rows = read_csv(ROOT / "client/intent_to_queue.csv", ("intent", "queue"))
    mapping = {}
    for row in rows:
        intent, queue = row["intent"].strip(), row["queue"].strip()
        if not intent or queue not in QUEUES or intent in mapping:
            raise ValueError("client/intent_to_queue.csv contains an empty, duplicate, or invalid mapping")
        mapping[intent] = queue
    mapping[OOS_INTENT] = OOS
    return mapping


def make_pipeline(settings):
    vectorizer = settings["vectorizer"]
    logistic = settings["logistic_regression"]
    ngram_range = tuple(vectorizer["ngram_range"])
    if len(ngram_range) != 2 or not (1 <= ngram_range[0] <= ngram_range[1]):
        raise ValueError("vectorizer.ngram_range must be two increasing positive integers")
    if int(vectorizer["max_features"]) < 1 or float(logistic["C"]) <= 0 or int(logistic["max_iter"]) < 1:
        raise ValueError("Invalid vectorizer or logistic-regression settings")
    return Pipeline([
        ("tfidf", TfidfVectorizer(
            ngram_range=ngram_range,
            max_features=int(vectorizer["max_features"]),
            sublinear_tf=bool(vectorizer["sublinear_tf"]),
        )),
        ("classifier", LogisticRegression(
            C=float(logistic["C"]),
            max_iter=int(logistic["max_iter"]),
            random_state=int(settings["seed"]),
        )),
    ])


def load_training_data(settings, path=None):
    path = path or ROOT / "data/splits/train.csv"
    rows = read_csv(path, ("text", "queue", "intent"))
    mapping = intent_mapping()
    for index, row in enumerate(rows, start=2):
        text, queue, intent = row["text"].strip(), row["queue"].strip(), row["intent"].strip()
        if not text:
            raise ValueError(f"Empty training text at {path}, row {index}")
        if queue not in QUEUES:
            raise ValueError(f"Invalid training queue at {path}, row {index}: {queue!r}")
        if intent not in mapping or mapping[intent] != queue:
            raise ValueError(f"Queue does not match the official intent map at {path}, row {index}")
    return rows


def load_oos_training(path=None):
    path = path or ROOT / "data/oos_train.csv"
    if not path.is_file():
        return []
    rows = read_csv(path, ("text", "queue"))
    for index, row in enumerate(rows, start=2):
        if not row["text"].strip() or row["queue"].strip() != OOS:
            raise ValueError(f"Expected non-empty OUT_OF_SCOPE examples in {path}, row {index}")
    return rows


def fit_and_save(settings, train_rows, oos_rows, model_paths=None):
    model_paths = model_paths or MODEL_PATHS
    mapping = intent_mapping()
    texts = [row["text"].strip() for row in train_rows]
    intents = [row["intent"].strip() for row in train_rows]
    queues = [row["queue"].strip() for row in train_rows]
    oos_texts = [row["text"].strip() for row in oos_rows]

    variants = [
        ("intent", texts, intents, False),
        ("queue", texts, queues, False),
    ]
    if oos_rows:
        variants.extend([
            ("intent_oos", texts + oos_texts, intents + [OOS_INTENT] * len(oos_rows), True),
            ("queue_oos", texts + oos_texts, queues + [OOS] * len(oos_rows), True),
        ])
    for name, fit_texts, labels, with_oos in variants:
        model = make_pipeline(settings)
        model.fit(fit_texts, labels)
        artifact = {
            "kind": "intent" if name.startswith("intent") else "queue",
            "pipeline": model,
            "intent_to_queue": mapping,
            "includes_oos": with_oos,
            "classes": list(model.named_steps["classifier"].classes_),
        }
        path = model_paths[name]
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(artifact, path, compress=3)
        print(f"Saved {display_path(path)} ({len(fit_texts)} messages)")
    print("Training complete. The OOS model variants are included when data/oos_train.csv exists.")


def check_labeled_validation(path):
    rows = read_csv(path, ("id", "text", "queue"))
    ids = [row["id"].strip() for row in rows]
    if any(not value for value in ids) or len(set(ids)) != len(ids):
        raise ValueError(f"{path} must have non-empty, unique ids")
    for index, row in enumerate(rows, start=2):
        if row["queue"].strip() not in set(QUEUES + [OOS]):
            raise ValueError(f"Invalid gold queue at {path}, row {index}")
    return rows


def model_probabilities(artifact, texts):
    safe_texts = [text if text is not None else "" for text in texts]
    pipeline = artifact["pipeline"]
    probabilities = pipeline.predict_proba(safe_texts)
    classes = artifact["classes"]
    if artifact["kind"] == "queue":
        qprobs = {name: [0.0] * len(texts) for name in QUEUES + [OOS]}
        for class_index, label in enumerate(classes):
            if label not in qprobs:
                raise ValueError(f"Model has an unsupported queue class: {label!r}")
            for row_index, row in enumerate(probabilities):
                qprobs[label][row_index] += float(row[class_index])
        return probabilities, qprobs

    mapping = artifact["intent_to_queue"]
    qprobs = {name: [0.0] * len(texts) for name in QUEUES + [OOS]}
    for class_index, intent in enumerate(classes):
        if intent not in mapping:
            raise ValueError(f"Intent is missing from the official map: {intent!r}")
        queue = mapping[intent]
        for row_index, row in enumerate(probabilities):
            qprobs[queue][row_index] += float(row[class_index])
    return probabilities, qprobs


def make_decisions(artifact, raw_probs, queue_probs, variant, threshold, fraud_floor, texts=None):
    classes = artifact["classes"]
    predictions, confidences = [], []
    for row_index, qprobs in enumerate(zip(*(queue_probs[q] for q in QUEUES + [OOS]))):
        qprobs = list(qprobs)
        if texts is not None and not str(texts[row_index] or "").strip():
            predictions.append(HUMAN)
            confidences.append(0.0)
            continue
        if variant == "intent_top":
            best_index = max(range(len(classes)), key=lambda i: raw_probs[row_index][i])
            label = classes[best_index]
            chosen = artifact["intent_to_queue"].get(label, OOS)
            confidence = float(raw_probs[row_index][best_index])
        else:
            best_index = max(range(len(qprobs)), key=qprobs.__getitem__)
            chosen = (QUEUES + [OOS])[best_index]
            confidence = float(qprobs[best_index])

        if chosen == OOS or confidence < threshold:
            chosen = HUMAN
        elif fraud_floor > 0 and chosen != "FRAUD" and qprobs[QUEUES.index("FRAUD")] >= fraud_floor:
            chosen = HUMAN
        predictions.append(chosen)
        confidences.append(confidence)
    return predictions, confidences


def load_model(variant, model_paths=None):
    model_paths = model_paths or MODEL_PATHS
    model_name = VARIANT_MODEL[variant]
    path = model_paths[model_name]
    if not path.is_file():
        raise ValueError(f"Model is missing: {path}. Run `python src/baseline.py train` first.")
    return joblib.load(path)


def write_predictions(rows, predictions, confidences, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["id", "queue", "confidence"])
        for row, queue, confidence in zip(rows, predictions, confidences):
            writer.writerow([row["id"].strip(), queue, f"{confidence:.8f}"])


def score_with_client(gold_path, pred_path, result_path):
    result_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        sys.executable, str(ROOT / "client/accept.py"), "score",
        "--gold", str(gold_path), "--pred", str(pred_path), "--out", str(result_path),
    ], cwd=ROOT, check=True)
    return json.loads(result_path.read_text(encoding="utf-8"))


def run_sweep(val_path, output_dir, thresholds, fraud_floors, train_path=None,
              oos_train_path=None, models_dir=None):
    settings = load_settings()
    train_rows = load_training_data(settings, train_path)
    oos_rows = load_oos_training(oos_train_path)
    model_paths = model_paths_in(models_dir) if models_dir else MODEL_PATHS
    fit_and_save(settings, train_rows, oos_rows, model_paths)
    val_rows = check_labeled_validation(val_path)
    val_texts = [row["text"] for row in val_rows]

    candidates = [
        ("intent_top", "intent", [0.0]),
        ("queue_sum", "intent", [0.0]),
        ("queue_sum_fraud", "intent", fraud_floors),
        ("direct_queue", "queue", [0.0]),
    ]
    if oos_rows:
        candidates.extend([
            ("queue_sum_oos", "intent_oos", [0.0]),
            ("direct_queue_oos", "queue_oos", [0.0]),
        ])

    output_dir.mkdir(parents=True, exist_ok=True)
    summary = []
    for variant, model_name, floors in candidates:
        artifact = joblib.load(model_paths[model_name])
        raw_probs, queue_probs = model_probabilities(artifact, val_texts)
        for floor in floors:
            for threshold in thresholds:
                name = f"{variant}_t{threshold:.3f}_f{floor:.3f}".replace(".", "p")
                folder = output_dir / name
                prediction_path = folder / "predictions.csv"
                result_path = folder / "score.json"
                predictions, confidences = make_decisions(
                    artifact, raw_probs, queue_probs, variant, threshold, floor, val_texts
                )
                write_predictions(val_rows, predictions, confidences, prediction_path)
                result = score_with_client(val_path, prediction_path, result_path)
                auto = result["auto"]
                summary.append({
                    "variant": variant,
                    "threshold": threshold,
                    "fraud_floor": floor,
                    "auto_share": auto / result["n"],
                    "misroute_rate": result["mis"] / auto if auto else 0.0,
                    "fraud_missed": result["fraud_missed"],
                    "fraud": result["fraud"],
                    "oos_auto": result["oos_auto"],
                    "oos": result["oos"],
                    "cost_per_1000": result["cost"],
                    "all_terms_pass": result["all_terms_pass"],
                    "predictions_file": display_path(prediction_path),
                    "score_file": display_path(result_path),
                })
                print(f"{variant:18s} threshold={threshold:.3f} fraud_floor={floor:.3f} "
                      f"auto={auto/result['n']:.1%} misroutes={result['mis']/auto if auto else 0:.1%} "
                      f"fraud_missed={result['fraud_missed']} oos_auto={result['oos_auto']} "
                      f"cost=Rs {result['cost']:,.0f} pass={result['all_terms_pass']}")

    summary_path = output_dir / "summary.csv"
    with summary_path.open("w", newline="", encoding="utf-8") as file:
        fields = list(summary[0]) if summary else []
        writer = csv.DictWriter(file, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(summary)
    print(f"Saved scorer-backed comparison: {summary_path}")
    print("Review candidates and record your decision in docs/DECISIONS.md; settings were not changed automatically.")


def model_paths_in(directory):
    return {name: directory / path.name for name, path in MODEL_PATHS.items()}


def run_write_val(val_path):
    settings = load_settings()
    val_rows = check_labeled_validation(val_path)
    cfg = settings["baseline"]
    artifact = load_model(cfg["variant"])
    texts = [row["text"] for row in val_rows]
    raw_probs, qprobs = model_probabilities(artifact, texts)
    preds, confidences = make_decisions(
        artifact, raw_probs, qprobs, cfg["variant"], cfg["threshold"], cfg["fraud_floor"], texts
    )
    prediction_path = ROOT / "results/val/baseline.csv"
    write_predictions(val_rows, preds, confidences, prediction_path)
    result_path = ROOT / "results/val/baseline.json"
    score_with_client(val_path, prediction_path, result_path)

    probability_path = ROOT / "results/val/baseline_probabilities.csv"
    probability_path.parent.mkdir(parents=True, exist_ok=True)
    with probability_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["id"] + [f"prob_{queue}" for queue in QUEUES + [OOS]])
        for row, values in zip(val_rows, zip(*(qprobs[q] for q in QUEUES + [OOS]))):
            writer.writerow([row["id"].strip()] + [f"{value:.8f}" for value in values])
    print(f"Saved queue probabilities: {probability_path}")


def run_predict(input_path, output_path, models_dir=None):
    settings = load_settings()
    rows = read_csv(input_path, ("id", "text"))
    ids = [row["id"].strip() for row in rows]
    if any(not value for value in ids) or len(ids) != len(set(ids)):
        raise ValueError("Prediction input needs non-empty, unique ids")
    cfg = settings["baseline"]
    artifact = load_model(cfg["variant"], model_paths_in(models_dir) if models_dir else None)
    raw_probs, qprobs = model_probabilities(artifact, [row["text"] for row in rows])
    preds, confidences = make_decisions(
        artifact, raw_probs, qprobs, cfg["variant"], cfg["threshold"], cfg["fraud_floor"],
        [row["text"] for row in rows]
    )
    write_predictions(rows, preds, confidences, output_path)
    print(f"Saved {len(rows)} predictions: {output_path}")


def parse_numbers(value, name):
    try:
        numbers = sorted(set(float(part.strip()) for part in value.split(",")))
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"{name} must be comma-separated numbers") from exc
    if not numbers or any(not math.isfinite(n) or not 0 <= n <= 1 for n in numbers):
        raise argparse.ArgumentTypeError(f"Every {name} value must be between 0 and 1")
    return numbers


def main():
    parser = argparse.ArgumentParser(description="TF-IDF/logistic-regression baseline workflow")
    parser.add_argument("command", nargs="?", choices=["train", "sweep", "write-val", "predict"], default="train")
    parser.add_argument("--input", type=Path, help="Prediction CSV containing id,text")
    parser.add_argument("--out", type=Path, help="Prediction output CSV")
    parser.add_argument("--train", type=Path, default=ROOT / "data/splits/train.csv")
    parser.add_argument("--val", type=Path, default=ROOT / "data/splits/val.csv")
    parser.add_argument("--oos-train", type=Path, default=ROOT / "data/oos_train.csv")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "results/val/baseline_sweep")
    parser.add_argument("--models-dir", type=Path, default=ROOT / "models")
    parser.add_argument("--thresholds", type=lambda x: parse_numbers(x, "thresholds"),
                        default=parse_numbers("0,0.05,0.10,0.15,0.20,0.25,0.30,0.35,0.40,0.45,0.50,0.55,0.60,0.65,0.70,0.75,0.80,0.85,0.90,0.95,1.0", "thresholds"))
    parser.add_argument("--fraud-floors", type=lambda x: parse_numbers(x, "fraud floors"),
                        default=parse_numbers("0.05,0.10,0.20,0.30", "fraud floors"))
    args = parser.parse_args()

    for name in ("train", "val", "oos_train", "output_dir", "models_dir"):
        path = getattr(args, name)
        if not path.is_absolute():
            setattr(args, name, ROOT / path)

    try:
        if args.command == "train":
            settings = load_settings()
            fit_and_save(settings, load_training_data(settings, args.train),
                         load_oos_training(args.oos_train), model_paths_in(args.models_dir))
        elif args.command == "sweep":
            run_sweep(args.val, args.output_dir, args.thresholds, args.fraud_floors,
                      args.train, args.oos_train, args.models_dir)
        elif args.command == "write-val":
            run_write_val(ROOT / "data/splits/val.csv")
        else:
            if args.input is None or args.out is None:
                parser.error("predict requires both --input and --out")
            input_path = args.input if args.input.is_absolute() else ROOT / args.input
            output_path = args.out if args.out.is_absolute() else ROOT / args.out
            run_predict(input_path, output_path, args.models_dir)
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()