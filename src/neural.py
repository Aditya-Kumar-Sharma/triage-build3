"""PyTorch text classifier: embedding bag + linear layer (owner: Neural Model Owner). Serves R3, R4.

  python src/neural.py train       train with early stopping, log losses every epoch, save model + curve
  python src/neural.py sweep       choose the neural model's OWN operating point on validation
  python src/neural.py write-val   results/val/neural.csv + .json (scored by the client's scorer)
  python src/neural.py predict --input FILE.csv --out OUT.csv

Architecture (the brief's Foundations 2): word/pair ids -> nn.EmbeddingBag(V, d, mode="mean")
-> dropout -> Linear(d, 77) -> softmax. Loss: cross-entropy. Queue probability = sum over its intents.

STOPPING RULE (written before training, see config/settings.json "neural"):
  train for at most max_epochs; after every epoch compute validation loss on the banking
  validation messages; keep the weights of the epoch with the LOWEST validation loss; stop when
  validation loss has not improved for `patience` epochs in a row.
"""
import argparse
import copy
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "client"))
import accept  # noqa: E402
import baseline as B  # noqa: E402
import tokens  # noqa: E402

MODEL_PT = ROOT / "models" / "neural_v1.pt"
MODEL_VOCAB = ROOT / "models" / "neural_v1_vocab.json"
LOSS_CSV = ROOT / "results" / "neural_loss.csv"
LOSS_PNG = ROOT / "results" / "neural_loss.png"


class Net(nn.Module):
    def __init__(self, vocab_size, dim, n_classes, dropout):
        super().__init__()
        self.emb = nn.EmbeddingBag(vocab_size, dim, mode="mean")
        self.drop = nn.Dropout(dropout)
        self.fc = nn.Linear(dim, n_classes)

    def forward(self, flat, offsets):
        return self.fc(self.drop(self.emb(flat, offsets)))


def batch(id_lists):
    flat = torch.tensor([i for ids in id_lists for i in ids], dtype=torch.long)
    lens = torch.tensor([len(ids) for ids in id_lists])
    offsets = torch.cumsum(lens, 0) - lens
    return flat, offsets


def run_epoch_eval(model, X, y, bs=512):
    model.eval()
    total, correct, n = 0.0, 0, len(X)
    with torch.no_grad():
        for s in range(0, n, bs):
            flat, off = batch(X[s:s + bs])
            logits = model(flat, off)
            yy = y[s:s + bs]
            total += F.cross_entropy(logits, yy, reduction="sum").item()
            correct += (logits.argmax(1) == yy).sum().item()
    return total / n, correct / n


def train():
    cfg = B.settings()["neural"]
    seed = B.settings()["seed"]
    torch.manual_seed(seed)
    np.random.seed(seed)
    tr = pd.read_csv(ROOT / "data" / "splits" / "train.csv")
    va = pd.read_csv(ROOT / "data" / "splits" / "val.csv")
    classes = sorted(tr.intent.unique())
    cidx = {c: i for i, c in enumerate(classes)}
    va = va[va.intent.isin(cidx)]  # out-of-scope rows have no intent to learn; they are used for the threshold, not the loss
    vocab = tokens.build_vocab(tr.text)
    Xtr = [tokens.encode(t, vocab) for t in tr.text]
    Xva = [tokens.encode(t, vocab) for t in va.text]
    ytr = torch.tensor([cidx[i] for i in tr.intent])
    yva = torch.tensor([cidx[i] for i in va.intent])

    model = Net(len(vocab) + 1, cfg["dim"], len(classes), cfg["dropout"])
    opt = torch.optim.Adam(model.parameters(), lr=cfg["lr"], weight_decay=cfg["weight_decay"])
    best_loss, best_state, best_epoch, wait, log = float("inf"), None, 0, 0, []
    g = torch.Generator().manual_seed(seed)
    for epoch in range(1, cfg["max_epochs"] + 1):
        model.train()
        order = torch.randperm(len(Xtr), generator=g).tolist()
        run, seen = 0.0, 0
        for s in range(0, len(order), cfg["batch_size"]):
            idx = order[s:s + cfg["batch_size"]]
            flat, off = batch([Xtr[i] for i in idx])
            loss = F.cross_entropy(model(flat, off), ytr[idx])
            opt.zero_grad()
            loss.backward()
            opt.step()
            run += loss.item() * len(idx)
            seen += len(idx)
        train_loss = run / seen
        val_loss, val_acc = run_epoch_eval(model, Xva, yva)
        improved = val_loss < best_loss - 1e-9
        if improved:
            best_loss, best_epoch, wait = val_loss, epoch, 0
            best_state = copy.deepcopy(model.state_dict())
        else:
            wait += 1
        log.append(dict(epoch=epoch, train_loss=round(train_loss, 5), val_loss=round(val_loss, 5),
                        val_acc=round(val_acc, 4), best_so_far=int(improved)))
        print(f"epoch {epoch:2d}  train {train_loss:.4f}  val {val_loss:.4f}  val_acc {val_acc:.3f}"
              f"{'  *best' if improved else ''}")
        if wait >= cfg["patience"]:
            print(f"Stopping rule fired: no improvement for {cfg['patience']} epochs. Best epoch {best_epoch}.")
            break
    model.load_state_dict(best_state)
    pd.DataFrame(log).to_csv(LOSS_CSV, index=False, lineterminator="\n")
    (ROOT / "models").mkdir(exist_ok=True)
    torch.save({"state_dict": model.state_dict(), "cfg": cfg, "classes": classes}, MODEL_PT)
    MODEL_VOCAB.write_text(json.dumps(vocab), encoding="utf-8")
    (ROOT / "results" / "neural_train_summary.json").write_text(json.dumps(
        {"best_epoch": best_epoch, "epochs_run": len(log), "best_val_loss": round(best_loss, 5),
         "patience": cfg["patience"], "max_epochs": cfg["max_epochs"], "seed": seed}, indent=2) + "\n")
    plot_curve(pd.DataFrame(log), best_epoch)
    print(f"Saved {MODEL_PT.name}, {MODEL_VOCAB.name}, results/neural_loss.csv, results/neural_loss.png")


def plot_curve(df, best_epoch):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(df.epoch, df.train_loss, label="training loss")
    ax.plot(df.epoch, df.val_loss, "--", label="validation loss")
    ax.axvline(best_epoch, color="grey", lw=1, label=f"kept epoch {best_epoch}")
    ax.set(xlabel="epoch", ylabel="cross-entropy loss", title="Neural model: loss per epoch")
    ax.legend()
    fig.tight_layout()
    fig.savefig(LOSS_PNG, dpi=130)


def load():
    ck = torch.load(MODEL_PT, map_location="cpu", weights_only=True)
    vocab = json.loads(MODEL_VOCAB.read_text(encoding="utf-8"))
    classes = ck["classes"]
    net = Net(len(vocab) + 1, ck["cfg"]["dim"], len(classes), ck["cfg"]["dropout"])
    net.load_state_dict(ck["state_dict"])
    net.eval()
    i2q = B.intent_to_queue()
    M = np.zeros((len(classes), len(B.QNAMES)))
    for i, c in enumerate(classes):
        M[i, B.QNAMES.index(i2q[c])] = 1
    return {"net": net, "vocab": vocab, "classes": classes, "M": M}


def probs(model, texts):
    X = [tokens.encode(t, model["vocab"]) for t in texts]
    out = []
    with torch.no_grad():
        for s in range(0, len(X), 512):
            flat, off = batch(X[s:s + 512])
            out.append(F.softmax(model["net"](flat, off), dim=1).numpy())
    P = np.vstack(out) if out else np.zeros((0, len(model["classes"])))
    return P, P @ model["M"]


def sweep():
    val = pd.read_csv(ROOT / "data" / "splits" / "val.csv")
    gold = dict(zip(val.id.astype(str), val.queue))
    ids = val.id.astype(str).tolist()
    model = load()
    P, Q = probs(model, val.text)
    plans = [("intent_top", [0.0]), ("queue_sum", [0.0]), ("queue_sum+fraud", B.FRAUD_FLOORS[1:])]
    rows = []
    for variant, floors in plans:
        base = "intent_top" if variant == "intent_top" else "queue_sum"
        for f in floors:
            for t in B.THRESHOLDS:
                preds, _ = B.decide(P, Q, model["classes"], model["M"], base, t, f)
                m = accept.metrics(gold, dict(zip(ids, preds)))
                rows.append(B.row_for(m, variant=variant, threshold=t, fraud_floor=f))
    df = pd.DataFrame(rows)
    df.to_csv(ROOT / "results" / "neural_sweep.csv", index=False, float_format="%.4f", lineterminator="\n")
    alts = []
    md = ["| Variant | Threshold | Fraud floor | Auto-routed | Misroutes among auto | Fraud missed | Out-of-scope auto | Cost per 1,000 | Verdict |", "|---|---|---|---|---|---|---|---|---|"]
    for variant, _ in plans:
        b, why = B.best(df[df.variant == variant].to_dict("records"))
        alts.append(dict(b, why=why))
        md.append(f"| {variant} | {b['threshold']} | {b['fraud_floor']} | {b['auto_share']:.1%} | {b['misroute_rate']:.1%} | "
                  f"{int(b['fraud_missed'])} of {int(b['fraud'])} | {int(b['oos_auto'])} of {int(b['oos'])} | Rs {b['cost']:,.0f} | {why} |")
    pd.DataFrame(alts).to_csv(ROOT / "results" / "neural_alternatives.csv", index=False, float_format="%.4f", lineterminator="\n")
    (ROOT / "results" / "dec003_numbers.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    ok = [a for a in alts if not a["why"].startswith("NO point")]
    pick = min(ok or alts, key=lambda a: a["cost"])
    cfg = B.settings()
    cfg["neural"].update(variant="intent_top" if pick["variant"] == "intent_top" else "queue_sum",
                         threshold=float(pick["threshold"]), fraud_floor=float(pick["fraud_floor"]),
                         chosen_label=pick["variant"],
                         note="chosen on validation by src/neural.py sweep; owner may override, then log a DEC entry")
    B.SETTINGS.write_text(json.dumps(cfg, indent=2) + "\n")
    print("\n".join(md))
    print(f"\nNeural operating point (validation only): {pick['variant']} t={pick['threshold']} f={pick['fraud_floor']} ({pick['why']})")


def predict_df(df, out_csv=None):
    c = B.settings()["neural"]
    model = load()
    P, Q = probs(model, df.text)
    preds, conf = B.decide(P, Q, model["classes"], model["M"], c["variant"], c["threshold"], c["fraud_floor"])
    out = pd.DataFrame({"id": df.id, "queue": preds, "confidence": np.round(conf, 4)})
    if out_csv:
        Path(out_csv).parent.mkdir(parents=True, exist_ok=True)
        out.to_csv(out_csv, index=False, lineterminator="\n")
    return out


def write_val():
    val = pd.read_csv(ROOT / "data" / "splits" / "val.csv")
    predict_df(val, ROOT / "results" / "val" / "neural.csv")
    B.score("data/splits/val.csv", "results/val/neural.csv", "results/val/neural.json")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["train", "sweep", "write-val", "predict"])
    ap.add_argument("--input")
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.cmd == "predict":
        predict_df(pd.read_csv(a.input), a.out)
        print("Wrote", a.out)
    else:
        {"train": train, "sweep": sweep, "write-val": write_val}[a.cmd]()
