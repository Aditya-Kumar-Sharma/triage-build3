"""Field samples A and B (owner: Product and Field Owner; scoring helper by Data Owner). Serves R6, D6.

  python src/field.py check      validate data/field_b.csv (labels, blanks, personal details)
  python src/field.py agree      labeller agreement for B -> results/field/b_agreement.txt
  python src/field.py score      score keyword, baseline, neural on A and B -> results/field/*.json + summary.md

Field samples are NEVER trained or tuned on. They are reported apart from the frozen test.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "client"))
import accept  # noqa: E402

FIELD = ROOT / "results" / "field"
SAMPLES = {"a": ROOT / "data" / "field_a.csv", "b": ROOT / "data" / "field_b.csv"}


def check():
    f = SAMPLES["b"]
    if not f.exists():
        sys.exit("data/field_b.csv not found. Create it with columns id,text,label_1,label_2,queue (see docs/FIELD_B_GUIDE.md).")
    df = pd.read_csv(f, dtype=str).fillna("")
    problems = 0
    labels = accept.QUEUES + [accept.OOS]
    for _, r in df.iterrows():
        if not r["text"].strip():
            print(f"{r['id']}: empty text"); problems += 1
        for c in ("label_1", "label_2", "queue"):
            if r[c] not in labels:
                print(f"{r['id']}: {c} = '{r[c]}' is not one of {labels}"); problems += 1
        if re.search(r"\d{6,}|@|https?://", r["text"]):
            print(f"{r['id']}: looks like a phone/account number, email or link. Remove personal details."); problems += 1
    print(f"{len(df)} messages checked, {problems} problem(s).")
    if problems:
        sys.exit(1)


def agree():
    FIELD.mkdir(parents=True, exist_ok=True)
    out = subprocess.run([sys.executable, "client/accept.py", "agree", "--file", "data/field_b.csv"], cwd=ROOT, capture_output=True, text=True)
    print(out.stdout, out.stderr)
    (FIELD / "b_agreement.txt").write_text(out.stdout, encoding="utf-8")
    if out.returncode:
        sys.exit(out.returncode)


def predictors():
    import keyword_router
    import baseline
    p = {"keyword": lambda path, df, out: keyword_router.run(str(path), out),
         "baseline": lambda path, df, out: baseline.predict_df(df, out)}
    try:
        import neural
        p["neural"] = lambda path, df, out: neural.predict_df(df, out)
    except ImportError:
        print("torch not installed: skipping the neural model.")
    return p


def score():
    FIELD.mkdir(parents=True, exist_ok=True)
    rows = []
    for key, path in SAMPLES.items():
        if not path.exists():
            print(f"Skipping field sample {key.upper()}: {path.name} not found")
            continue
        df = pd.read_csv(path)
        gold = accept.load_gold(path)
        for name, fn in predictors().items():
            pred_csv = FIELD / f"{key}_{name}.csv"
            fn(path, df, pred_csv)
            subprocess.run([sys.executable, "client/accept.py", "score", "--gold", str(path), "--pred", str(pred_csv),
                            "--out", str(FIELD / f"{key}_{name}.json")], cwd=ROOT, check=True, capture_output=True)
            m = accept.metrics(gold, accept.load_pred(pred_csv, gold))
            rows.append(f"| {key.upper()} | {name} | {m['n']} | {m['auto'] / m['n']:.1%} | "
                        f"{(m['mis'] / m['auto'] if m['auto'] else 0):.1%} | {m['fraud_missed']} of {m['fraud']} | "
                        f"{m['oos_auto']} of {m['oos']} | Rs {m['cost']:,.0f} |")
    head = ["| Sample | System | Messages | Auto-routed | Misroutes among auto | Fraud missed | Out-of-scope auto | Cost per 1,000 |", "|---|---|---|---|---|---|---|---|"]
    text = "\n".join(head + rows) + "\n\nField samples are a guide, not a verdict: they are small and written by other people.\n"
    (FIELD / "summary.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "agree", "score"])
    {"check": check, "agree": agree, "score": score}[ap.parse_args().cmd]()
