"""Route ONE message with a saved model, no training (owner: Product and Field Owner). Serves R7, D1-D3.

  python src/predict.py "There is a payment on my card I don't recognise"
  python src/predict.py "" --system neural          # empty input -> HUMAN
  python src/predict.py "text" --json

Prints the queue (or HUMAN), the confidence, the reason, and the git tag/commit so a demo shows what is running.
Guardrails: empty text, text with no letters, text where no word is known to the model, and any model
loading error all return HUMAN. This command never crashes on bad input.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "client"))

MAX_CHARS = 2000
LETTERS = re.compile(r"[A-Za-z]")


def version():
    try:
        return subprocess.run(["git", "describe", "--tags", "--always"], cwd=ROOT, capture_output=True,
                              text=True, timeout=10).stdout.strip() or "no-git"
    except Exception:
        return "no-git"


def human(reason, conf=0.0):
    return {"queue": "HUMAN", "confidence": round(float(conf), 4), "reason": reason}


def route(text, system=None):
    try:
        if not isinstance(text, str) or not text.strip():
            return human("empty input")
        text = text.strip()[:MAX_CHARS]
        if not LETTERS.search(text):
            return human("no letters in the message")
        import baseline as B
        cfg = B.settings()
        system = system or cfg["predict"]["system"]
        if system == "baseline":
            import joblib
            c = cfg["baseline"]
            model = joblib.load(ROOT / c["model_file"])
            vocab = model["vec"].vocabulary_
            known = sum(1 for w in re.findall(r"[a-z0-9']+", text.lower()) if w in vocab)
            probs_fn = B.probs
        elif system == "neural":
            import neural as N
            import tokens
            c = cfg["neural"]
            model = N.load()
            known = tokens.known_words(text, model["vocab"])
            probs_fn = N.probs
        else:
            return human(f"unknown system {system}")
        if known == 0:
            return human("no word of the message is known to the model")
        P, Q = probs_fn(model, [text])
        q, conf = B.decide(P, Q, model["classes"], model["M"], c["variant"], c["threshold"], c["fraud_floor"])
        top = float(conf[0])
        if q[0] == "HUMAN":
            return human("below the confidence threshold, or a guardrail fired (fraud floor / out of scope)", top)
        return {"queue": q[0], "confidence": round(top, 4), "reason": f"{system}, threshold {c['threshold']}"}
    except Exception as e:  # never crash a helpdesk call
        return human(f"system error ({type(e).__name__}); handed to a person")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("text", nargs="?", default="")
    ap.add_argument("--system", choices=["baseline", "neural"])
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    r = route(a.text, a.system)
    r["version"] = version()
    if a.json:
        print(json.dumps(r))
    else:
        print(f"{r['queue']}  confidence={r['confidence']}  ({r['reason']})  [version {r['version']}]")
