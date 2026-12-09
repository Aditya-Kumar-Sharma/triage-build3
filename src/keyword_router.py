"""Apply the bank's ordered keyword rules to a CSV of support messages.

Run from the repository root:
    python src/keyword_router.py --input data/splits/val.csv --output results/val/keyword.csv
"""

import argparse
import csv
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ALLOWED_QUEUES = {
    "FRAUD", "CARDS", "CHARGES", "TRANSFERS", "TOPUPS", "ACCOUNT", "CASH"
}


def load_rules(path):
    """Load rules in their file order; the first matching rule wins."""
    rules = []
    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        required = {"order", "queue", "pattern"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError(f"Rules file must contain columns: {', '.join(sorted(required))}")

        for row in reader:
            queue = row["queue"].strip()
            if queue not in ALLOWED_QUEUES:
                raise ValueError(f"Unknown queue in rules file: {queue!r}")
            rules.append((int(row["order"]), queue, re.compile(row["pattern"], re.IGNORECASE)))

    rules.sort(key=lambda rule: rule[0])
    if not rules:
        raise ValueError("Rules file contains no rules")
    return rules


def route_message(message, rules):
    """Return the queue for the first matching rule, or HUMAN if none match."""
    for _order, queue, pattern in rules:
        if pattern.search(message):
            return queue
    return "HUMAN"


def make_predictions(input_path, output_path, rules):
    with input_path.open(newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        required = {"id", "text"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError(f"Input CSV must contain columns: {', '.join(sorted(required))}")

        predictions = []
        seen_ids = set()
        for row in reader:
            message_id = row["id"].strip()
            if not message_id:
                raise ValueError("Input contains a row with an empty id")
            if message_id in seen_ids:
                raise ValueError(f"Input contains duplicate id: {message_id}")
            seen_ids.add(message_id)
            predictions.append((message_id, route_message(row["text"] or "", rules)))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as destination:
        writer = csv.writer(destination, lineterminator="\n")
        writer.writerow(["id", "queue"])
        writer.writerows(predictions)
    return len(predictions)


def main():
    parser = argparse.ArgumentParser(description="Route messages using the client's keyword rules.")
    parser.add_argument("--input", type=Path, default=ROOT / "data/splits/val.csv",
                        help="CSV with id and text columns (default: validation split)")
    parser.add_argument("--output", type=Path, default=ROOT / "results/val/keyword.csv",
                        help="Where to write id,queue predictions")
    parser.add_argument("--rules", type=Path, default=ROOT / "client/keyword_rules.csv",
                        help="Client rules CSV")
    args = parser.parse_args()

    if not args.input.is_absolute():
        args.input = ROOT / args.input
    if not args.rules.is_absolute():
        args.rules = ROOT / args.rules
    for path in (args.input, args.rules):
        if not path.is_file():
            parser.error(f"File not found: {path}")
    if not args.output.is_absolute():
        args.output = ROOT / args.output

    rules = load_rules(args.rules)
    count = make_predictions(args.input, args.output, rules)
    print(f"Wrote {count} predictions to {args.output}")


if __name__ == "__main__":
    main()
