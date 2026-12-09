"""Evidence snapshot for the strict evaluator (prompts/04_strict_evaluator.md).

Gathers what an assessor would look at into one markdown file: the tree, the
history, who committed what, the README and docs, every result file, the
frozen-test log, the code in src/, and the evidence found for R1 to R10.

  python tools/snapshot.py              writes snapshot.md in the repository root
  python tools/snapshot.py --stdout     prints it instead
  python tools/snapshot.py --no-run     skips running the leak check

Paste snapshot.md, with the evaluator prompt, into a capable chat model.
Do not commit snapshot.md: it is regenerated whenever you need it.
Standard library only.
"""
import argparse
import csv
import glob
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IST = timezone(timedelta(hours=5, minutes=30))
CAP = 60000
SKIP_DIRS = {".git", "__pycache__", ".venv", "node_modules", ".ipynb_checkpoints", ".mypy_cache", ".pytest_cache"}
TEXT_EXT = {".py", ".md", ".txt", ".csv", ".json", ".yml", ".yaml", ".toml", ".cfg", ".ini", ".sh", ".ipynb", ".tsv", ".log"}


def git(*args):
    try:
        out = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=60)
        return out.stdout.strip() if out.returncode == 0 else ""
    except Exception:
        return ""


def rel(p):
    return str(Path(p).relative_to(ROOT))


def cut(text, limit):
    text = text.strip()
    return text if len(text) <= limit else text[:limit].rstrip() + f"\n\n[cut at {limit:,} of {len(text):,} characters]"


def size_label(n):
    return f"{n / 1048576:.1f} MiB" if n >= 1048576 else f"{n / 1024:.0f} KiB" if n >= 1024 else f"{n} B"


def tree(depth=3):
    lines = []

    def walk(d, level):
        try:
            entries = sorted(d.iterdir(), key=lambda p: (p.is_file(), p.name.lower()))
        except OSError:
            return
        for p in entries:
            if p.name in SKIP_DIRS or rel(p).startswith("data/raw"):
                continue
            if p.is_dir():
                lines.append("  " * level + p.name + "/")
                if level + 1 < depth:
                    walk(p, level + 1)
                else:
                    count = sum(1 for _ in p.rglob("*") if _.is_file())
                    lines.append("  " * (level + 1) + f"... {count} file(s)")
            else:
                size = p.stat().st_size
                big = f"  ({size_label(size)})" if size > 1048576 else ""
                lines.append("  " * level + p.name + big)
    walk(ROOT, 0)
    return "\n".join(lines[:400]) + ("\n[tree cut at 400 lines]" if len(lines) > 400 else "")


def history(n):
    out = git("log", f"-{n}", "--format=%h%x1f%aN%x1f%cI%x1f%s")
    rows = []
    for line in out.splitlines():
        h, name, when, subject = (line.split("\x1f") + ["", "", "", ""])[:4]
        try:
            when = datetime.fromisoformat(when).astimezone(IST).strftime("%a %d %b %H:%M")
        except ValueError:
            pass
        rows.append(f"{h}  {when}  {name}: {subject[:100]}")
    return "\n".join(rows) or "no commits"


def per_author():
    out = git("log", "--format=%aN%x1f%aE%x1f%cI")
    people = {}
    for line in out.splitlines():
        parts = line.split("\x1f")
        if len(parts) != 3 or "[bot]" in parts[0]:
            continue
        key = parts[1].lower() or parts[0]
        p = people.setdefault(key, {"name": parts[0], "count": 0, "first": parts[2], "last": parts[2]})
        p["count"] += 1
        p["first"] = min(p["first"], parts[2])
        p["last"] = max(p["last"], parts[2])
    rows = ["| Person | Commits | First | Last |", "|---|---|---|---|"]
    for p in sorted(people.values(), key=lambda v: -v["count"]):
        f = datetime.fromisoformat(p["first"]).astimezone(IST).strftime("%d %b %H:%M")
        l = datetime.fromisoformat(p["last"]).astimezone(IST).strftime("%d %b %H:%M")
        rows.append(f"| {p['name']} | {p['count']} | {f} | {l} |")
    return "\n".join(rows) if people else "no commits"


def tags():
    out = git("tag", "--list", "--format=%(refname:short)  %(objectname:short)  %(creatordate:iso)")
    return out or "no tags"


def docs(limit):
    parts = []
    files = [ROOT / "README.md"] + sorted(Path(p) for p in glob.glob(str(ROOT / "docs" / "*.md")))
    for f in files:
        if f.exists():
            parts.append(f"### {rel(f)}\n\n" + cut(f.read_text(encoding="utf-8", errors="replace"), limit))
    for f in sorted(Path(p) for p in glob.glob(str(ROOT / "docs" / "*.csv"))):
        lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
        body = [l for l in lines if not l.startswith("TEMPLATE:")]
        parts.append(f"### {rel(f)}\n\n{max(len(body) - 1, 0)} data row(s). First rows:\n```\n" + "\n".join(body[:8]) + "\n```")
    return "\n\n".join(parts) or "no README or docs"


def results():
    rows = ["| File | Messages | Auto-routed | Misroutes among auto | Fraud missed | Out-of-scope auto | Cost per 1,000 | All terms | Commit |",
            "|---|---|---|---|---|---|---|---|---|"]
    found = 0
    for f in sorted(glob.glob(str(ROOT / "results" / "**" / "*.json"), recursive=True)):
        try:
            d = json.loads(Path(f).read_text(encoding="utf-8"))
        except Exception:
            rows.append(f"| {rel(f)} | not valid JSON | | | | | | | |")
            continue
        if not isinstance(d, dict) or "n" not in d:
            continue
        found += 1
        auto = d.get("auto", 0)
        mis = d.get("mis", 0) / auto if auto else 0
        rows.append(f"| {rel(f)} | {d['n']} | {auto / d['n']:.1%} | {mis:.1%} | {d.get('fraud_missed', 0)} of {d.get('fraud', 0)} | "
                    f"{d.get('oos_auto', 0)} of {d.get('oos', 0)} | Rs {d.get('cost', 0):,.0f} | "
                    f"{'pass' if d.get('all_terms_pass') else 'fail'} | {d.get('commit', '')} |")
    return "\n".join(rows) if found else "no result files from client/accept.py"


def test_log():
    p = ROOT / "results" / "test_runs.log"
    return "```\n" + p.read_text(encoding="utf-8").strip() + "\n```" if p.exists() else "no frozen-test runs logged"


def code():
    rows = ["| File | Lines | Last changed by |", "|---|---|---|"]
    files = [Path(p) for p in glob.glob(str(ROOT / "src" / "**" / "*"), recursive=True)]
    files = [f for f in files if f.is_file() and not any(x in SKIP_DIRS for x in f.parts)]
    for f in sorted(files):
        try:
            n = len(f.read_text(encoding="utf-8", errors="replace").splitlines()) if f.suffix in TEXT_EXT else "binary"
        except OSError:
            n = "?"
        who = git("log", "-1", "--format=%aN", "--", rel(f))
        rows.append(f"| {rel(f)} | {n} | {who} |")
    return "\n".join(rows) if files else "src/ is empty"


def matches(patterns, name_regex):
    out = []
    for pat in patterns:
        for f in glob.glob(str(ROOT / pat), recursive=True):
            if Path(f).is_file() and re.search(name_regex, Path(f).name, re.I) and not any(x in SKIP_DIRS for x in Path(f).parts):
                out.append(rel(f))
    return sorted(set(out))


def contains(patterns, regex):
    out = []
    for pat in patterns:
        for f in glob.glob(str(ROOT / pat), recursive=True):
            p = Path(f)
            if p.is_file() and p.suffix in TEXT_EXT and not any(x in SKIP_DIRS for x in p.parts):
                try:
                    if re.search(regex, p.read_text(encoding="utf-8", errors="replace"), re.I):
                        out.append(rel(f))
                except OSError:
                    pass
    return sorted(set(out))


def leak_result(run):
    train, val = ROOT / "data/splits/train.csv", ROOT / "data/splits/val.csv"
    if not (train.exists() and val.exists()):
        return "split files not found"
    if not run:
        return "not run (--no-run)"
    try:
        out = subprocess.run([sys.executable, "client/accept.py", "leaks", "--train", str(train), "--val", str(val)],
                             cwd=ROOT, capture_output=True, text=True, timeout=180)
        return (out.stdout.strip().splitlines() or ["no output"])[-1]
    except Exception as e:
        return f"could not run: {e}"


def evidence(run):
    readme = (ROOT / "README.md").read_text(encoding="utf-8", errors="replace") if (ROOT / "README.md").exists() else ""
    err_lines = (ROOT / "docs/ERROR_SHEET.csv").read_text(encoding="utf-8", errors="replace").splitlines() \
        if (ROOT / "docs/ERROR_SHEET.csv").exists() else []
    err_rows = max(len([l for l in err_lines if l.strip() and not l.startswith("TEMPLATE:")]) - 1, 0)
    tagged = git("rev-parse", "--verify", "--quiet", "v1-freeze^{commit}")
    final = matches(["results/final/*"], r"\.json$")
    m = re.search(r"^##\s+videos?\s*$(.*?)(?=^##\s|\Z)", readme, re.I | re.M | re.S)
    videos = m.group(1) if m else ""
    filled = [l for l in readme.splitlines() if not re.search(r"<[^<>\n]+>", l)]

    def says(regex):
        return "yes" if any(re.search(regex, l, re.I) for l in filled) else "no"

    lim = re.search(r"^##\s+(known )?limitations?\s*$(.*?)(?=^##\s|\Z)", readme, re.I | re.M | re.S)
    lim_filled = "yes" if lim and any(l.strip() and not re.search(r"<[^<>\n]+>", l) for l in lim.group(2).splitlines()) else "no"
    n_stamps = len(re.findall(r"\b\d{1,2}:\d{2}\b", videos))
    n_hashes = len(re.findall(r"\b[0-9a-f]{7,40}\b", videos))

    def show(items):
        return ", ".join(items) if items else "nothing found"

    rows = [
        ("R1 Fixed, leak-free splits", f"{show(matches(['data/splits/*'], r'.'))}; leak check: {leak_result(run)}"),
        ("R2 Keyword router and TF-IDF + LR on validation", show(matches(["results/val/*"], r"^(keyword|baseline).*\.json$"))),
        ("R3 PyTorch model, loss per epoch, stopping rule",
         show(matches(["results/**/*", "docs/**/*", "models/**/*"], r"loss")) + "; README states a stopping rule: "
         + says(r"stopping rule|early stopping|patience")),
        ("R4 Operating point chosen on validation, per model",
         "charts: " + show(matches(["results/**/*", "docs/**/*"], r"(trade.?off|threshold).*\.(png|svg|pdf|jpe?g)$"))
         + "; code or config mentioning a threshold: "
         + show([f for f in contains(["src/**/*", "config*/**/*", "*.json", "*.yml", "*.yaml", "*.toml"], r"threshold") if not f.endswith(".md")])
         + "; docs/DECISIONS.md: " + ("present" if (ROOT / "docs/DECISIONS.md").exists() else "missing")),
        ("R5 30 misroutes read, one change made", f"docs/ERROR_SHEET.csv rows: {err_rows}; before and after files: "
         + show(matches(["results/**/*"], r"(before|after)"))),
        ("R6 Field samples A and B reported apart", show(matches(["results/field/*"], r".")) + "; README reports agreement or kappa with a number: "
         + ("yes" if re.search(r"(kappa|agreement)[^\d\n]{0,30}\d", readme, re.I) else "no")),
        ("R7 predict command, empty input to HUMAN", show(matches(["src/**/*"], r"^predict")) + "; saved models: "
         + show(matches(["models/**/*"], r"\.(pt|pth|pkl|joblib|json|bin|npz|onnx)$"))),
        ("R8 Frozen-test runs at v1-freeze, verdict and limitations", f"tag v1-freeze: {'yes ' + tagged[:7] if tagged else 'no'}; "
         f"final results: {show(final)}; README verdict words: {'yes' if re.search(r'PASS|FAIL', readme) else 'no'}; "
         f"limitations: {lim_filled}"),
        ("R9 Main video, 8 to 10 minutes, one chapter per member", show(matches(["video/*"], r"^main.*\.(mp4|mov|webm|mkv|m4v)$"))
         + f"; chapter times in the README's Videos section: {n_stamps}"),
        ("R10 Top-up video, about 3 minutes, on what improved", show(matches(["video/*"], r"^topup.*\.(mp4|mov|webm|mkv|m4v)$"))
         + f"; commit hashes in the README's Videos section: {n_hashes}"),
    ]
    return "| Requirement | Evidence found |\n|---|---|\n" + "\n".join(f"| {a} | {b} |" for a, b in rows)


def build(run, doc_limit, log_n):
    head = git("rev-parse", "--short", "HEAD") or "no commits"
    branch = git("rev-parse", "--abbrev-ref", "HEAD") or "?"
    remote = git("config", "--get", "remote.origin.url") or ROOT.name
    sections = [
        f"# Evidence snapshot\n\nRepository: {remote}\nBranch {branch} at {head}, generated {datetime.now(IST):%a %d %b %Y %H:%M} IST.",
        "## Evidence for the ten requirements\n\n" + evidence(run),
        "## Results from client/accept.py\n\n" + results(),
        "## Frozen-test log\n\n" + test_log(),
        "## Commits per person\n\n" + per_author(),
        "## Tags\n\n```\n" + tags() + "\n```",
        "## Code in src/\n\n" + code(),
        "## Tree (three levels)\n\n```\n" + tree() + "\n```",
        f"## Last {log_n} commits\n\n```\n" + history(log_n) + "\n```",
        "## README and docs\n\n" + docs(doc_limit),
    ]
    return "\n\n".join(sections) + "\n"


def main():
    ap = argparse.ArgumentParser(description="Evidence snapshot for the strict evaluator")
    ap.add_argument("--stdout", action="store_true", help="print instead of writing snapshot.md")
    ap.add_argument("--no-run", action="store_true", help="do not run the leak check")
    a = ap.parse_args()
    text = ""
    for doc_limit, log_n in [(4000, 80), (2500, 60), (1500, 40), (800, 30)]:
        text = build(not a.no_run, doc_limit, log_n)
        if len(text) <= CAP:
            break
    if len(text) > CAP:
        text = text[:CAP] + f"\n\n[snapshot cut at {CAP:,} characters; the full repository has more]\n"
    if a.stdout:
        print(text)
    else:
        (ROOT / "snapshot.md").write_text(text, encoding="utf-8")
        print(f"Wrote snapshot.md ({len(text):,} characters). Paste it with prompts/04_strict_evaluator.md into a chat model.")


if __name__ == "__main__":
    main()
