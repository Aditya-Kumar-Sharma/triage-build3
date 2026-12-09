"""Draw a validation threshold trade-off chart from the official scorer summary."""

import argparse
import csv
import json
from pathlib import Path

import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[1]
SETTINGS_PATH = ROOT / "src/settings.json"
REQUIRED_COLUMNS = {
    "threshold", "auto_share", "misroute_rate", "cost_per_1000"
}


def load_summary(path):
    with path.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames or not REQUIRED_COLUMNS.issubset(reader.fieldnames):
            raise ValueError(f"Summary must contain columns: {', '.join(sorted(REQUIRED_COLUMNS))}")
        rows = list(reader)
    if not rows:
        raise ValueError(f"Summary has no threshold rows: {path}")
    for row in rows:
        for column in REQUIRED_COLUMNS:
            row[column] = float(row[column])
    return sorted(rows, key=lambda row: row["threshold"])


def make_chart(summary_path, output_path, variant, fraud_floor):
    rows = load_summary(summary_path)
    if rows and "variant" in rows[0]:
        rows = [row for row in rows if row.get("variant") == variant and
                abs(float(row.get("fraud_floor", 0.0)) - fraud_floor) < 1e-9]
        if not rows:
            raise ValueError(f"No sweep rows for variant={variant!r}, fraud_floor={fraud_floor:g}")
        rows.sort(key=lambda row: float(row["threshold"]))
    thresholds = [row["threshold"] for row in rows]
    auto_share = [row["auto_share"] for row in rows]
    misroute_rate = [row["misroute_rate"] for row in rows]
    costs = [row["cost_per_1000"] for row in rows]

    figure, (metrics_ax, cost_ax) = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
    metrics_ax.plot(thresholds, auto_share, marker="o", label="Auto-routed share")
    metrics_ax.plot(thresholds, misroute_rate, marker="o", label="Misroute rate among auto-routed")
    metrics_ax.axhline(0.70, color="green", linestyle="--", label="Minimum auto-routed: 70%")
    metrics_ax.axhline(0.03, color="red", linestyle=":", label="Maximum misroute rate: 3%")
    metrics_ax.set_ylabel("Share of messages")
    metrics_ax.set_ylim(0, 1.02)
    metrics_ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda value, _position: f"{value:.0%}"))
    metrics_ax.grid(True, alpha=0.25)
    metrics_ax.legend(loc="best", fontsize=8)

    cost_ax.plot(thresholds, costs, marker="o", color="darkorange", label="Estimated cost per 1,000")
    cost_ax.axhline(12000, color="red", linestyle="--", label="Maximum cost: Rs 12,000")
    cost_ax.set_xlabel("Confidence threshold (validation data)")
    cost_ax.set_ylabel("Cost (Rs per 1,000 messages)")
    cost_ax.grid(True, alpha=0.25)
    cost_ax.legend(loc="best", fontsize=8)

    figure.suptitle(f"TF-IDF baseline: {variant}, fraud floor {fraud_floor:g} (validation)")
    figure.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output_path, dpi=160, bbox_inches="tight")
    plt.close(figure)
    print(f"Saved chart: {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Chart the baseline validation threshold trade-off.")
    parser.add_argument("--summary", type=Path,
                        default=ROOT / "results/val/baseline_sweep/summary.csv")
    parser.add_argument("--output", type=Path,
                        default=ROOT / "results/val/threshold_tradeoff.png")
    parser.add_argument("--variant", help="Variant to plot (defaults to src/settings.json)")
    parser.add_argument("--fraud-floor", type=float,
                        help="Fraud probability floor to plot (defaults to src/settings.json)")
    args = parser.parse_args()
    if not args.summary.is_absolute():
        args.summary = ROOT / args.summary
    if not args.output.is_absolute():
        args.output = ROOT / args.output
    if not args.summary.is_file():
        parser.error(f"File not found: {args.summary}. Run `python src/baseline.py sweep` first.")
    try:
        settings = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        baseline = settings.get("baseline", {})
        variant = args.variant or baseline.get("variant", "queue_sum")
        fraud_floor = args.fraud_floor if args.fraud_floor is not None else float(baseline.get("fraud_floor", 0.0))
        make_chart(args.summary, args.output, variant, fraud_floor)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
