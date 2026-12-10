"""Data module (owner: Data and Evaluation Owner). Serves R1.

  python src/data.py split     build data/splits/train.csv and val.csv (fixed seed, leak-free)
  python src/data.py audit     write results/audit.txt with the numbers DATA_AUDIT.md asks for
  python src/data.py sample50  write docs/label_read_50.csv for the two-person label read

Text is normalised with the SAME rule as client/accept.py, so our leak check and the client's agree.
Rules (recorded in docs/DECISIONS.md DEC-001):
  * a text that appears under two different intents is dropped (counted in the audit);
  * repeated texts (after normalising) stay together on one side of the split;
  * the split is stratified by intent, 80/20, seed 42;
  * the 100 out-of-scope validation messages are added to validation.
"""
import argparse
import sys
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "client"))
import accept  # noqa: E402  (the client's scorer; we reuse its norm())

SEED = 42
VAL_FRACTION = 0.2
RAW_TRAIN = ROOT / "data" / "raw" / "banking77_train.csv"
SPLITS = ROOT / "data" / "splits"


def intent_map():
    m = pd.read_csv(ROOT / "client" / "intent_to_queue.csv")
    return dict(zip(m.intent, m.queue))


def load_train():
    if not RAW_TRAIN.exists():
        sys.exit("STOP: run  python client/build_data.py  first.")
    df = pd.read_csv(RAW_TRAIN).rename(columns={"category": "intent"})
    mapping = intent_map()
    missing = set(df.intent) - set(mapping)
    if missing:
        sys.exit(f"STOP: intents without a queue: {sorted(missing)}")
    df["queue"] = df.intent.map(mapping)
    df["norm"] = df.text.map(accept.norm)
    return df


def build_split():
    df = load_train()
    n_intents = df.groupby("norm").intent.nunique()
    conflicts = set(n_intents[n_intents > 1].index)
    clean = df[~df.norm.isin(conflicts)]
    groups = clean.drop_duplicates("norm")[["norm", "intent"]]
    g_train, g_val = train_test_split(groups, test_size=VAL_FRACTION, stratify=groups.intent, random_state=SEED)
    train = clean[clean.norm.isin(set(g_train.norm))].copy()
    val = clean[clean.norm.isin(set(g_val.norm))].copy()

    oos = pd.read_csv(ROOT / "data" / "oos_val.csv")
    oos["norm"] = oos.text.map(accept.norm)
    train_norms = set(train.norm)
    dropped_oos = int(oos.norm.isin(train_norms).sum())
    oos = oos[~oos.norm.isin(train_norms)].copy()
    oos["intent"] = "out_of_scope"

    train = train.sample(frac=1, random_state=SEED).reset_index(drop=True)
    val = pd.concat([val, oos[["text", "queue", "intent", "norm"]]], ignore_index=True)
    val = val.sample(frac=1, random_state=SEED).reset_index(drop=True)
    train.insert(0, "id", [f"TR{i:05d}" for i in range(1, len(train) + 1)])
    val.insert(0, "id", [f"VA{i:05d}" for i in range(1, len(val) + 1)])

    SPLITS.mkdir(parents=True, exist_ok=True)
    cols = ["id", "text", "queue", "intent"]
    train[cols].to_csv(SPLITS / "train.csv", index=False, lineterminator="\n")
    val[cols].to_csv(SPLITS / "val.csv", index=False, lineterminator="\n")
    print(f"raw rows {len(df)}; conflicting texts dropped {len(conflicts)}; "
          f"train {len(train)}; val {len(val)} (incl. {len(oos)} out-of-scope; {dropped_oos} oos dropped as train overlap)")
    print("Now run:  python client/accept.py leaks --train data/splits/train.csv --val data/splits/val.csv")


def words(s):
    return len(str(s).split())


def audit():
    df = load_train()
    out = []
    p = out.append
    p("DATA AUDIT NUMBERS (written by src/data.py audit; seed %d)" % SEED)
    p("\n## 2. Counts and balance")
    per_intent = df.intent.value_counts()
    p(f"intents: {len(per_intent)}; messages per intent min {per_intent.min()} median {int(per_intent.median())} max {per_intent.max()}")
    p("smallest five:\n" + per_intent.tail(5).to_string())
    p("largest five:\n" + per_intent.head(5).to_string())
    q_train = df.queue.value_counts()
    p("training messages per queue:\n" + q_train.to_string())
    fz = ROOT / "data" / "frozen_test.csv"
    if fz.exists():
        fzd = pd.read_csv(fz)
        mix = pd.DataFrame({"train_share": q_train / q_train.sum(), "frozen_share": fzd.queue.value_counts(normalize=True)})
        p("queue mix, training vs frozen test (shares):\n" + mix.round(3).to_string())
    p("\n## 3. Message length (words)")
    w = df.text.map(words)
    p(f"shortest {w.min()}, median {w.median()}, 95th pct {w.quantile(.95)}, longest {w.max()}")
    p("five shortest:\n" + "\n".join(df.loc[w.nsmallest(5).index, "text"].astype(str)))
    p("five longest (first 150 chars):\n" + "\n".join(df.loc[w.nlargest(5).index, "text"].astype(str).str[:150]))
    p("\n## 4. Repeats and conflicts")
    p("normalisation rule: accept.norm = lower-case, non [a-z0-9] -> space, collapse spaces")
    p(f"repeated texts after normalising (extra copies): {len(df) - df.norm.nunique()}")
    ni = df.groupby("norm").intent.nunique()
    p(f"texts with two or more intents: {(ni > 1).sum()}")
    nq = df.groupby("norm").queue.nunique()
    p(f"texts that would land in two or more QUEUES: {(nq > 1).sum()}")
    p("\n## 5. Overlaps")
    tn = set(df.norm)
    for name in ["frozen_test.csv", "field_a.csv", "field_b.csv"]:
        f = ROOT / "data" / name
        if f.exists():
            t = pd.read_csv(f).text.map(accept.norm)
            p(f"{name}: {int(t.isin(tn).sum())} of {len(t)} texts also appear in raw training")
    tr, va = SPLITS / "train.csv", SPLITS / "val.csv"
    if tr.exists() and va.exists():
        a, b = pd.read_csv(tr), pd.read_csv(va)
        p(f"split: train {len(a)}, val {len(b)} ({int((b.queue == 'OUT_OF_SCOPE').sum())} out of scope)")
        p("val queue counts:\n" + b.queue.value_counts().to_string())
    text = "\n".join(out) + "\n"
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "audit.txt").write_text(text, encoding="utf-8")
    print(text)


def sample50():
    df = load_train()
    s = df.sample(50, random_state=7)[["text", "intent", "queue"]].reset_index(drop=True)
    s.insert(0, "id", [f"S{i:02d}" for i in range(1, 51)])
    s["member_1"] = ""
    s["member_2"] = ""
    s.to_csv(ROOT / "docs" / "label_read_50.csv", index=False, lineterminator="\n")
    print("Wrote docs/label_read_50.csv (seed 7). Two members fill member_1 / member_2 with agree, disagree or unsure.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["split", "audit", "sample50"])
    {"split": build_split, "audit": audit, "sample50": sample50}[ap.parse_args().cmd]()
