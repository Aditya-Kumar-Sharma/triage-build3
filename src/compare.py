"""Comparison table of the three systems on validation, read from the scorer's JSON files. Serves R3/R4 (Stage 3 gate).

  python src/compare.py     -> results/comparison_val.md
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    head = ["| System | Auto-routed | Misroutes among auto | Fraud missed | Out-of-scope auto | Cost per 1,000 | All terms | File |", "|---|---|---|---|---|---|---|---|"]
    rows = []
    for name in ["keyword", "baseline", "neural"]:
        f = ROOT / "results" / "val" / f"{name}.json"
        if not f.exists():
            rows.append(f"| {name} | not scored yet | | | | | | {f.relative_to(ROOT)} |")
            continue
        d = json.loads(f.read_text())
        auto = d["auto"]
        rows.append(f"| {name} | {auto / d['n']:.1%} | {(d['mis'] / auto if auto else 0):.1%} | {d['fraud_missed']} of {d['fraud']} | "
                    f"{d['oos_auto']} of {d['oos']} | Rs {d['cost']:,.0f} | {'pass' if d['all_terms_pass'] else 'fail'} | {f.relative_to(ROOT)} |")
    text = "\n".join(head + rows) + "\n\nValidation numbers are a guide; the verdict is the frozen test at the tag (Stage 4).\n"
    (ROOT / "results" / "comparison_val.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
