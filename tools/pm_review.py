"""Strict PM review for Build 3, run every morning by .github/workflows/pm-review.yml.

What it does, in order:
  1. Works out where the build should be today (Build 3 calendar, IST).
  2. Runs the gate checks for yesterday's gate (strict) and tonight's gate (early
     warning). No AI is involved in this part, so it always runs.
  3. If the repository secret PM_API_KEY is set, asks a free model to act as a
     very strict product manager on those results (prompt: prompts/03_strict_pm.md).
  4. Posts everything as one comment on the issue titled "PM review".

The PM is advisory and carries no marks. Answer its questions in the issue.

Run it yourself (prints instead of posting):
  python tools/pm_review.py --dry-run --no-llm
  python tools/pm_review.py --dry-run --no-llm --date 2026-12-08T09:00

Standard library only, so the workflow needs no install step.
"""
import argparse
import csv
import glob
import json
import math
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IST = timezone(timedelta(hours=5, minutes=30))
TEMPLATE_MARK = "TEMPLATE:"
ISSUE_TITLE = "PM review"
DEFAULT_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
DEFAULT_MODEL = "gemini-3.1-flash-lite"   # free on the Gemini API when this kit was made; change PM_MODEL if it moves


def ist(y, mo, d, h=0, mi=0):
    return datetime(y, mo, d, h, mi, tzinfo=IST)


# Build 3 calendar. Every gate closes at 23:59 IST. The improvement deadline is proposed.
KICKOFF = ist(2026, 12, 7)
GATES = {
    "stage1": ist(2026, 12, 7, 23, 59),
    "stage2": ist(2026, 12, 8, 23, 59),
    "stage3": ist(2026, 12, 9, 23, 59),
    "stage4": ist(2026, 12, 10, 23, 59),
}
FREEZE_DAY = ist(2026, 12, 10)
PRESENT_START = ist(2026, 12, 11)
PRESENT_END = ist(2026, 12, 12, 23, 59)
TOPUP_DEADLINE = ist(2026, 12, 13, 23, 59)
IMPROVE_DEADLINE = ist(2026, 12, 20, 23, 59)

STAGE_NAMES = {
    "stage1": "Stage 1, Frame (Mon 7 Dec)",
    "stage2": "Stage 2, Baseline (Tue 8 Dec)",
    "stage3": "Stage 3, Neural (Wed 9 Dec)",
    "stage4": "Stage 4, Freeze (Thu 10 Dec)",
    "present": "Presentations (Fri 11 and Sat 12 Dec)",
    "topup": "Top-up video (due Sun 13 Dec, 23:59 IST)",
    "improve": "Improved submission (due Sun 20 Dec, 23:59 IST, proposed)",
}
FINAL_SYSTEMS = ["keyword", "baseline", "neural"]
NOW = datetime.now(IST)   # replaced by --date when testing


def gate_title(name, gate, strict):
    when = f"{gate:%a} {gate.day} {gate:%b}, 23:59 IST"
    if strict:
        return f"{name} (closed {when})"
    if NOW.date() == gate.date():
        return f"{name} (closes tonight, 23:59 IST)"
    return f"{name} (closes {when})"


# ---------------------------------------------------------------- helpers

def git(*args):
    try:
        out = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=60)
        return out.stdout.strip() if out.returncode == 0 else ""
    except Exception:
        return ""


def rel(path):
    return str(Path(path).relative_to(ROOT)) if Path(path).is_absolute() else str(path)


def first_line(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                if line.strip():
                    return line.strip()
    except OSError:
        return None
    return ""


def is_filled(path):
    """True when the file exists, has content and no longer starts with the template marker."""
    p = ROOT / path
    if not p.exists():
        return None
    line = first_line(p)
    return bool(line) and not line.startswith(TEMPLATE_MARK)


def read_json(path):
    try:
        return json.loads((ROOT / path).read_text(encoding="utf-8"))
    except Exception:
        return None


def csv_is_template(path):
    line = first_line(ROOT / path)
    return bool(line) and line.startswith(TEMPLATE_MARK)


def csv_rows(path):
    """Data rows of a CSV, skipping a template marker line and the header."""
    p = ROOT / path
    if not p.exists():
        return None
    lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    if lines and lines[0].startswith(TEMPLATE_MARK):
        lines = lines[1:]
    rows = list(csv.reader(lines))
    return [r for r in rows[1:] if any(c.strip() for c in r)]


def find(patterns, name_regex):
    hits = []
    for pat in patterns:
        for f in glob.glob(str(ROOT / pat), recursive=True):
            if Path(f).is_file() and re.search(name_regex, Path(f).name, re.I):
                hits.append(rel(f))
    return sorted(set(hits))


def grep_files(patterns, regex):
    hits = []
    for pat in patterns:
        for f in glob.glob(str(ROOT / pat), recursive=True):
            try:
                if Path(f).is_file() and re.search(regex, Path(f).read_text(encoding="utf-8", errors="replace"), re.I):
                    hits.append(rel(f))
            except OSError:
                pass
    return sorted(set(hits))


def parse_time(text):
    try:
        return datetime.fromisoformat(text).astimezone(IST)
    except ValueError:
        return None


def commits():
    """All commits on the current branch: hash, author name, email, commit time (IST), subject."""
    out = git("log", "--format=%h%x1f%aN%x1f%aE%x1f%cI%x1f%s")
    rows = []
    for line in out.splitlines():
        parts = line.split("\x1f")
        if len(parts) == 5:
            h, name, email, when, subject = parts
            rows.append({"hash": h, "name": name, "email": email.lower(), "time": parse_time(when), "subject": subject})
    return rows


def human_authors(rows):
    people = {}
    for c in rows:
        if "[bot]" in c["name"] or c["email"].endswith("[bot]@users.noreply.github.com"):
            continue
        key = c["email"] or c["name"]
        people.setdefault(key, {"name": c["name"], "count": 0})
        people[key]["count"] += 1
    return people


def test_runs():
    p = ROOT / "results" / "test_runs.log"
    if not p.exists():
        return []
    runs = []
    for row in csv.DictReader(p.read_text(encoding="utf-8").splitlines(), delimiter="\t"):
        try:
            row["when"] = datetime.strptime(row.get("time_ist", ""), "%Y-%m-%d %H:%M").replace(tzinfo=IST)
        except ValueError:
            row["when"] = None
        runs.append(row)
    return runs


# ---------------------------------------------------------------- the checks

class Report:
    def __init__(self):
        self.groups = []

    def group(self, title):
        self.groups.append((title, []))

    def add(self, status, text, path=""):
        self.groups[-1][1].append((status, text, path))

    def need(self, strict, ok, text, path="", due=""):
        """PASS when ok; when not ok, FAIL if the gate has passed, otherwise WARN with the due time."""
        if ok:
            self.add("PASS", text, path)
        elif strict:
            self.add("FAIL", text, path)
        else:
            self.add("WARN", f"{text} (due {due})" if due else text, path)

    def counts(self):
        c = {"PASS": 0, "FAIL": 0, "WARN": 0}
        for _, items in self.groups:
            for s, _, _ in items:
                c[s] += 1
        return c

    def markdown(self):
        out = []
        for title, items in self.groups:
            out.append(f"### {title}")
            for s, text, path in items:
                out.append(f"- **{s}** {text}" + (f" `{path}`" if path else ""))
            out.append("")
        return "\n".join(out)


def check_filled(r, strict, path, what, due):
    state = is_filled(path)
    if state is None:
        r.need(strict, False, f"{what}: file missing", path, due)
    elif state is False:
        r.need(strict, False, f"{what}: empty or still the template", path, due)
    else:
        r.add("PASS", f"{what}: filled in", path)


def margin_notes(m):
    """Warn when a validation result passes a term with almost no room. Rule of thumb, not a client term."""
    notes = []
    fraud_limit = math.floor(m.get("fraud", 0) * 4 / 240 + 1e-9)
    if m.get("fraud") and m.get("fraud_missed", 0) >= max(fraud_limit, 1) and m.get("fraud_missed", 0) <= fraud_limit:
        notes.append(f"fraud missed {m['fraud_missed']} of {m['fraud']} sits on the limit ({fraud_limit})")
    oos_limit = math.floor(m.get("oos", 0) * 0.10 + 1e-9)
    if m.get("oos") and oos_limit and 0.8 * oos_limit < m.get("oos_auto", 0) <= oos_limit:
        notes.append(f"out-of-scope auto-routed {m['oos_auto']} of {m['oos']} is close to the limit ({oos_limit})")
    if m.get("n"):
        share = m.get("auto", 0) / m["n"]
        if 0.70 <= share < 0.72:
            notes.append(f"auto-routed {share:.1%} is less than 2 points above the 70% floor")
    if m.get("auto"):
        mis = m.get("mis", 0) / m["auto"]
        if 0.025 < mis <= 0.03:
            notes.append(f"misroutes {mis:.1%} are close to the 3% limit")
    if 10000 <= m.get("cost", 0) < 12000:
        notes.append(f"cost Rs {m['cost']:,.0f} per 1,000 is close to Rs 12,000")
    return notes


def result_check(r, strict, path, what, due, margins=False):
    data = read_json(path)
    if (ROOT / path).exists() and data is None:
        r.add("FAIL", f"{what}: file is not valid JSON from client/accept.py", path)
        return None
    if data is None:
        r.need(strict, False, f"{what}: no result file", path, due)
        return None
    verdict = "all client terms pass" if data.get("all_terms_pass") else "fails at least one client term"
    r.add("PASS", f"{what}: scored, {verdict}", path)
    if margins:
        for note in margin_notes(data):
            r.add("WARN", f"{what}: no margin, {note}", path)
    return data


def leak_check(r, strict, due):
    train, val = ROOT / "data/splits/train.csv", ROOT / "data/splits/val.csv"
    if not (train.exists() and val.exists()):
        r.need(strict, False, "Fixed split committed (data/splits/train.csv and val.csv)", "data/splits/", due)
        return
    tracked = git("ls-files", "data/splits/train.csv", "data/splits/val.csv").split()
    r.need(strict, len(tracked) == 2, "Split files are committed, not only on a laptop", "data/splits/", due)
    try:
        out = subprocess.run([sys.executable, "client/accept.py", "leaks", "--train", str(train), "--val", str(val)],
                             cwd=ROOT, capture_output=True, text=True, timeout=180)
        last = (out.stdout.strip().splitlines() or ["no output"])[-1]
        r.need(strict, out.returncode == 0, f"Leak check: {last}", "client/accept.py leaks", due)
    except Exception as e:
        r.add("WARN", f"Leak check could not run: {e}", "client/accept.py")


VIDEO_EXT = r"\.(mp4|mov|webm|mkv|m4v)$"


def video_file(stem):
    return find(["video/*"], r"^" + stem + VIDEO_EXT)


def readme_section(title_regex):
    """Text of the README section whose level-2 heading matches title_regex, up to the next level-2 heading."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8", errors="replace") if (ROOT / "README.md").exists() else ""
    m = re.search(r"^##\s+(" + title_regex + r")\s*$(.*?)(?=^##\s|\Z)", readme, re.I | re.M | re.S)
    return m.group(2) if m else ""


PLACEHOLDER = r"<[^<>\n]+>"


def readme_says(regex, placeholders_ok=False):
    """True when a README line matches regex and, unless placeholders_ok, no longer carries a template <placeholder>."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8", errors="replace") if (ROOT / "README.md").exists() else ""
    return any(re.search(regex, line, re.I) and (placeholders_ok or not re.search(PLACEHOLDER, line))
               for line in readme.splitlines())


def section_filled(title_regex):
    """True when the README section has at least one line of the team's own text."""
    return any(line.strip() and not re.search(PLACEHOLDER, line) for line in readme_section(title_regex).splitlines())


def main_video_checks(r, strict, due):
    found = video_file("main")
    r.need(strict, bool(found), "Main video committed, 8 to 10 minutes (R9)", ", ".join(found) or "video/main.mp4", due)
    stamps = re.findall(r"\b\d{1,2}:\d{2}\b", readme_section(r"videos?"))
    r.need(strict, len(stamps) >= 3, f"Chapter times for the main video in the README ({len(stamps)} found)",
           "README.md, Videos", due)


def stage1(r, strict, all_commits):
    due = "Mon 7 Dec, 23:59 IST"
    r.group(gate_title("Gate 1, Frame", GATES["stage1"], strict))
    check_filled(r, strict, "docs/PRD.md", "PRD v1 with TRIAGE", due)
    check_filled(r, strict, "docs/DATA_AUDIT.md", "Data audit", due)
    leak_check(r, strict, due)
    kw_src = grep_files(["src/**/*.py", "src/**/*.ipynb"], r"keyword_rules")
    r.need(strict, bool(kw_src), "Keyword router in src/ reads client/keyword_rules.csv", ", ".join(kw_src) or "src/", due)
    result_check(r, strict, "results/val/keyword.json", "Keyword router on validation", due)
    check_filled(r, strict, "docs/CONTRIBUTIONS.md", "Roles recorded", due)
    r.need(False, (ROOT / "data/field_b.csv").exists(), "Field sample B collection started", "data/field_b.csv",
           "Wed 9 Dec, 23:59 IST")
    people = human_authors(all_commits)
    r.need(strict, len(people) >= 3, (f"{len(people)} person has commits" if len(people) == 1 else f"{len(people)} people have commits") + " (a team of three or four needs every member committing)",
           "git log", due)


def stage2(r, strict, all_commits):
    due = "Tue 8 Dec, 23:59 IST"
    r.group(gate_title("Gate 2, Baseline", GATES["stage2"], strict))
    result_check(r, strict, "results/val/baseline.json", "TF-IDF + logistic regression on validation", due, margins=True)
    charts = find(["results/**/*", "docs/**/*"], r"(trade.?off|threshold).*\.(png|svg|pdf|jpe?g)$")
    r.need(strict, bool(charts), "Threshold trade-off chart", ", ".join(charts[:3]) or "results/", due)
    check_filled(r, strict, "docs/DECISIONS.md", "Decision log with alternatives eliminated by number", due)
    rows = csv_rows("docs/ERROR_SHEET.csv")
    r.need(strict, bool(rows), f"Error sheet started ({len(rows or [])} rows)", "docs/ERROR_SHEET.csv", due)
    if rows and csv_is_template("docs/ERROR_SHEET.csv"):
        r.add("WARN", "Error sheet still starts with the TEMPLATE line. Delete it", "docs/ERROR_SHEET.csv")
    early = [x for x in test_runs() if x["when"] and x["when"] < FREEZE_DAY]
    if early:
        r.add("WARN", f"{len(early)} frozen-test run(s) before the freeze day. The frozen test is for the end, not for tuning",
              "results/test_runs.log")
    else:
        r.add("PASS", "No frozen-test runs before the freeze day", "results/test_runs.log")


def stage3(r, strict, all_commits):
    due = "Wed 9 Dec, 23:59 IST"
    r.group(gate_title("Gate 3, Neural", GATES["stage3"], strict))
    logs = find(["results/**/*", "docs/**/*", "models/**/*"], r"loss.*\.(csv|json|txt|log|tsv)$")
    curves = find(["results/**/*", "docs/**/*"], r"loss.*\.(png|svg|pdf|jpe?g)$")
    r.need(strict, bool(logs), "Loss log, train and validation loss per epoch", ", ".join(logs[:3]) or "results/", due)
    r.need(strict, bool(curves), "Loss curve image", ", ".join(curves[:3]) or "results/", due)
    readme = (ROOT / "README.md").read_text(encoding="utf-8", errors="replace") if (ROOT / "README.md").exists() else ""
    r.need(strict, readme_says(r"stopping rule|early stopping|patience"), "Stopping rule stated in the README",
           "README.md", due)
    result_check(r, strict, "results/val/neural.json", "PyTorch model on validation", due, margins=True)
    fa = find(["results/field/*"], r"^a_.*\.json$")
    fb = find(["results/field/*"], r"^b_.*\.json$")
    r.need(strict, bool(fa), "Field sample A scored", ", ".join(fa) or "results/field/", due)
    r.need(strict, bool(fb), "Field sample B scored", ", ".join(fb) or "results/field/", due)
    r.need(strict, readme_says(r"(kappa|agreement)[^\d\n]{0,30}\d", placeholders_ok=True),
           "Agreement between the two labellers reported, with a number", "README.md", due)
    main_video_checks(r, strict, due)
    times = [parse_time(x) for x in git("log", "--format=%cI", "--", "data/splits/val.csv").splitlines()]
    changed = [t for t in times if t and t > GATES["stage1"]]
    if changed:
        r.add("WARN", f"Validation split changed {len(changed)} time(s) after Gate 1. Explain why in docs/DECISIONS.md",
              "data/splits/val.csv")
    elif (ROOT / "data/splits/val.csv").exists():
        r.add("PASS", "Validation split unchanged since Gate 1", "data/splits/val.csv")


def freeze_checks(r, strict):
    due = "Thu 10 Dec, 23:59 IST"
    r.group(gate_title("Gate 4, Freeze", GATES["stage4"], strict))
    tag = git("rev-parse", "--verify", "--quiet", "v1-freeze^{commit}")
    r.need(strict, bool(tag), "Tag v1-freeze exists", "git tag", due)
    in_tag = set(git("ls-tree", "-r", "--name-only", "v1-freeze").splitlines()) if tag else set()
    for s in FINAL_SYSTEMS:
        r.need(strict, f"results/final/{s}.json" in in_tag, f"Frozen-test result for {s} at the tag", f"results/final/{s}.json", due)
    runs = test_runs()
    for s in FINAL_SYSTEMS:
        mine = [x for x in runs if x.get("name") == s]
        if not mine:
            r.need(strict, False, f"Frozen-test run for {s} logged", "results/test_runs.log", due)
            continue
        last = mine[-1]
        if last.get("tree") != "clean":
            r.add("WARN", f"Last frozen-test run for {s} was made with uncommitted changes", "results/test_runs.log")
        if tag and last.get("commit"):
            if git("rev-parse", "--verify", "--quiet", last["commit"] + "^{commit}"):
                same = subprocess.run(["git", "diff", "--quiet", last["commit"], "v1-freeze", "--", "src", "models", "client"],
                                      cwd=ROOT).returncode == 0
                if same:
                    r.add("PASS", f"Frozen-test run for {s} (commit {last['commit']}) used the same code as v1-freeze",
                          "results/test_runs.log")
                else:
                    r.add("FAIL" if strict else "WARN",
                          f"Frozen-test run for {s} (commit {last['commit']}) used different code from v1-freeze. "
                          "Rerun it on the tagged code", "results/test_runs.log")
            else:
                r.add("WARN", f"Commit {last['commit']} of the {s} run is not in this repository. Push it", "results/test_runs.log")
        if len(mine) > 2:
            r.add("WARN", f"{len(mine)} frozen-test runs for {s}. Two are expected: one at v1-freeze, one at v2-improved",
                  "results/test_runs.log")
    readme = (ROOT / "README.md").read_text(encoding="utf-8", errors="replace") if (ROOT / "README.md").exists() else ""
    r.need(strict, bool(re.search(r"\bPASS\b|\bFAIL\b", readme)), "README verdict table, pass or fail per client term",
           "README.md", due)
    r.need(strict, section_filled(r"known limitations?|limitations?"), "README states known limitations", "README.md", due)
    rows = csv_rows("docs/ERROR_SHEET.csv") or []
    r.need(strict, len(rows) >= 30, f"Error sheet has {len(rows)} of 30 rows", "docs/ERROR_SHEET.csv", due)
    if rows and csv_is_template("docs/ERROR_SHEET.csv"):
        r.add("WARN", "Error sheet still starts with the TEMPLATE line. Delete it", "docs/ERROR_SHEET.csv")
    check_filled(r, strict, "docs/CONTRIBUTIONS.md", "Contributions file", due)
    predict = find(["src/**/*"], r"^predict.*\.py$")
    r.need(strict, bool(predict), "A predict command in src/", ", ".join(predict) or "src/", due)
    return tag


def presentation_checks(r, tag):
    r.group("Presentations (Fri 11 and Sat 12 Dec): demo from the tag")
    if not tag:
        r.add("FAIL", "No v1-freeze tag, so there is nothing frozen to demo", "git tag")
        return
    changed = git("diff", "--name-only", "v1-freeze", "HEAD", "--", "src", "models", "results").splitlines()
    if changed:
        r.add("WARN", f"{len(changed)} file(s) in src/, models/ or results/ changed after v1-freeze. Demo from the tag", ", ".join(changed[:5]))
    else:
        r.add("PASS", "src/, models/ and results/ unchanged since v1-freeze", "")


def topup_checks(r, strict):
    due = "Sun 13 Dec, 23:59 IST"
    r.group(gate_title("Top-up video", TOPUP_DEADLINE, strict))
    found = video_file("topup")
    r.need(strict, bool(found), "Top-up video committed, about 3 minutes, on what improved since the main video (R10)",
           ", ".join(found) or "video/topup.mp4", due)
    section = readme_section(r"videos?")
    hashes = re.findall(r"\b[0-9a-f]{7,40}\b", section)
    r.need(strict, bool(hashes), f"Commits behind the top-up changes listed in the README ({len(hashes)} found)",
           "README.md, Videos", due)
    for h in hashes[:10]:
        if not git("rev-parse", "--verify", "--quiet", h + "^{commit}"):
            r.add("WARN", f"Commit {h} named in the README is not in this repository", "README.md, Videos")


def improvement_checks(r, strict, all_commits):
    due = "Sun 20 Dec, 23:59 IST, proposed"
    r.group(("Improved submission (closed Sun 20 Dec, 23:59 IST, proposed)" if strict
             else "Improved submission (due Sun 20 Dec, 23:59 IST, proposed)"))
    after = [c for c in all_commits if c["time"] and c["time"] >= PRESENT_START]
    r.need(strict, bool(after), f"{len(after)} commit(s) since the presentations began", "git log", due)
    for key, info in human_authors(after).items():
        r.add("PASS", f"{info['name']}: {info['count']} commit(s) after the presentations", "git log")
    check_filled(r, strict, "docs/FEEDBACK_LOG.md", "Feedback log, each item with its commit", due)
    tag = git("rev-parse", "--verify", "--quiet", "v2-improved^{commit}")
    r.need(strict, bool(tag), "Tag v2-improved exists", "git tag", due)


def hygiene(r, all_commits):
    r.group("Repository hygiene (every run)")
    client_commits = git("log", "--format=%h", "--", "client", ":(exclude)client/__pycache__").splitlines()
    if len(client_commits) > 1:
        r.add("WARN", f"client/ changed in {len(client_commits) - 1} commit(s) after it was added. Use the client's files unchanged",
              "client/")
    else:
        r.add("PASS", "client/ unchanged since it was added", "client/")
    tracked = git("ls-files").splitlines()
    junk = [f for f in tracked if re.search(r"(^|/)(\.env|__pycache__|\.ipynb_checkpoints|node_modules|\.venv)(/|$)|\.pyc$", f)]
    r.add("WARN" if junk else "PASS", f"{len(junk)} junk or secret file(s) tracked" + (": " + ", ".join(junk[:5]) if junk else ""), ".gitignore")
    big = []
    for f in tracked:
        p = ROOT / f
        if p.is_file() and p.stat().st_size > 50 * 1024 * 1024:
            big.append(f"{f} ({p.stat().st_size / 1048576:.0f} MiB)")
    r.add("WARN" if big else "PASS", "Files over 50 MiB: " + (", ".join(big) if big else "none"), "")
    people = human_authors(all_commits)
    summary = ", ".join(f"{v['name']} {v['count']}" for v in sorted(people.values(), key=lambda v: -v["count"]))
    r.add("PASS" if people else "WARN", f"Commits per person: {summary or 'none yet'}", "git log")


# ---------------------------------------------------------------- GitHub API

def api(method, url, token, body=None):
    req = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body is not None else None)
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    req.add_header("User-Agent", "build3-pm-review")
    if body is not None:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode() or "null")


def pull_request_checks(r, token, repo, base):
    r.group("Pull requests (GitHub)")
    try:
        merged = []
        for page in range(1, 4):
            prs = api("GET", f"{base}/repos/{repo}/pulls?state=closed&per_page=100&page={page}", token)
            merged += [p for p in prs if p.get("merged_at")]
            if len(prs) < 100:
                break
        per_author, unreviewed = {}, []
        for p in merged:
            login = p["user"]["login"]
            per_author[login] = per_author.get(login, 0) + 1
            reviews = api("GET", f"{base}/repos/{repo}/pulls/{p['number']}/reviews?per_page=100", token)
            if not any(x.get("state") == "APPROVED" and x["user"]["login"] != login for x in reviews):
                unreviewed.append(f"#{p['number']}")
        r.add("PASS" if per_author else "WARN",
              "Merged pull requests per author: " + (", ".join(f"{k} {v}" for k, v in sorted(per_author.items())) or "none yet"), "")
        r.add("WARN" if unreviewed else "PASS",
              f"{len(unreviewed)} merged pull request(s) with no approving review from a teammate"
              + (": " + ", ".join(unreviewed[:10]) if unreviewed else ""), "")
    except Exception as e:
        r.add("WARN", f"Could not read pull requests: {e}", "")


def post_comment(token, repo, base, body):
    issues = []
    for page in range(1, 4):
        batch = api("GET", f"{base}/repos/{repo}/issues?state=all&per_page=100&page={page}", token)
        issues += [i for i in batch if "pull_request" not in i and i.get("title") == ISSUE_TITLE]
        if len(batch) < 100:
            break
    issues.sort(key=lambda i: (i.get("state") != "open", i["number"]))
    if issues:
        number = issues[0]["number"]
    else:
        created = api("POST", f"{base}/repos/{repo}/issues", token, {
            "title": ISSUE_TITLE,
            "body": "The strict PM posts here every morning at 08:00 IST. Answer its questions in this issue. "
                    "The PM is advisory and carries no marks."})
        number = created["number"]
    api("POST", f"{base}/repos/{repo}/issues/{number}/comments", token, {"body": body[:65000]})
    return number


# ---------------------------------------------------------------- the model

FALLBACK_PROMPT = (
    "You are a very strict product manager for a four-day student ML build: a support-inbox triage model for a bank. "
    "You receive the day's stage, automatic gate checks and a short repository snapshot. Judge only what the evidence "
    "shows. Reply in at most 250 words with: a RED, AMBER or GREEN call for today; the three hardest questions the team "
    "must answer in this issue; one thing to stop doing; the single most important thing to finish before tonight's "
    "gate. Never write code or do the work for them."
)


def ask_model(report_md):
    key = os.environ.get("PM_API_KEY", "").strip()
    if not key:
        return None, "No PM_API_KEY secret, so only the automatic checks ran."
    base = (os.environ.get("PM_BASE_URL") or DEFAULT_BASE_URL).strip().rstrip("/")
    model = (os.environ.get("PM_MODEL") or DEFAULT_MODEL).strip()
    prompt_file = ROOT / "prompts" / "03_strict_pm.md"
    system = prompt_file.read_text(encoding="utf-8") if prompt_file.exists() else FALLBACK_PROMPT
    body = {"model": model, "temperature": 0.2,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": report_md[:24000]}]}
    last_error = ""
    for attempt in range(2):
        try:
            req = urllib.request.Request(f"{base}/chat/completions", method="POST", data=json.dumps(body).encode())
            req.add_header("Authorization", f"Bearer {key}")
            req.add_header("Content-Type", "application/json")
            req.add_header("User-Agent", "build3-pm-review")
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode())
            text = data["choices"][0]["message"]["content"].strip()
            if text:
                return text, f"Model: {model}"
            last_error = "empty reply"
        except urllib.error.HTTPError as e:
            last_error = f"HTTP {e.code} from the model endpoint"
        except Exception as e:
            last_error = f"{type(e).__name__}: {e}"
        if attempt == 0:
            time.sleep(5)
    return None, f"The model call failed ({last_error}), so only the automatic checks are shown."


# ---------------------------------------------------------------- snapshot and assembly

def phase(now):
    if now < KICKOFF:
        return "setup", None, "stage1"
    for i, key in enumerate(["stage1", "stage2", "stage3", "stage4"]):
        if now <= GATES[key]:
            previous = ["setup", "stage1", "stage2", "stage3"][i]
            return key, previous, key
    if now <= PRESENT_END:
        return "present", "stage4", "topup"
    if now <= TOPUP_DEADLINE:
        return "topup", "stage4", "topup"
    if now <= IMPROVE_DEADLINE:
        return "improve", "topup", "improve"
    return "closed", "improve", None


def results_table():
    rows = []
    for f in sorted(glob.glob(str(ROOT / "results/**/*.json"), recursive=True)):
        d = read_json(rel(f))
        if not isinstance(d, dict) or "n" not in d:
            continue
        auto = d.get("auto", 0)
        rows.append(f"| {rel(f)} | {d['n']} | {auto / d['n']:.1%} | {d.get('mis', 0) / auto if auto else 0:.1%} | "
                    f"{d.get('fraud_missed', 0)} of {d.get('fraud', 0)} | {d.get('oos_auto', 0)} of {d.get('oos', 0)} | "
                    f"Rs {d.get('cost', 0):,.0f} | {'pass' if d.get('all_terms_pass') else 'fail'} |")
    if not rows:
        return "No result files yet."
    head = "| File | Messages | Auto-routed | Misroutes among auto | Fraud missed | Out-of-scope auto | Cost per 1,000 | All terms |\n|---|---|---|---|---|---|---|---|"
    return head + "\n" + "\n".join(rows)


def snapshot(all_commits):
    tree = []
    for p in sorted(ROOT.rglob("*")):
        parts = p.relative_to(ROOT).parts
        if any(x in (".git", "__pycache__", ".venv", "node_modules", ".ipynb_checkpoints") for x in parts):
            continue
        if parts[:2] == ("data", "raw") or len(parts) > 2:
            continue
        tree.append(("  " * (len(parts) - 1)) + parts[-1] + ("/" if p.is_dir() else ""))
    log = "\n".join(f"{c['hash']} {c['time']:%a %d %b %H:%M} {c['name']}: {c['subject'][:80]}"
                    for c in all_commits[:20] if c["time"])
    tags = git("tag", "--list") or "none"
    return (f"Tree (two levels):\n```\n" + "\n".join(tree[:120]) + "\n```\n"
            f"Tags: {tags.replace(chr(10), ', ')}\n\nLast 20 commits:\n```\n{log or 'none'}\n```\n\n"
            f"Key numbers:\n\n{results_table()}\n")


def build_report(now, all_commits, token, repo, base):
    current, previous, upcoming = phase(now)
    r = Report()
    stage_fn = {"stage1": stage1, "stage2": stage2, "stage3": stage3}
    tag = None
    if previous in stage_fn:
        stage_fn[previous](r, True, all_commits)
    if previous in ("stage4", "topup"):
        tag = freeze_checks(r, True)
    if previous == "topup":
        topup_checks(r, True)
    if upcoming in stage_fn:
        stage_fn[upcoming](r, False, all_commits)
    if upcoming == "stage4":
        freeze_checks(r, False)
    if current == "present":
        presentation_checks(r, tag)
    if upcoming == "topup":
        topup_checks(r, False)
    if current == "improve":
        improvement_checks(r, False, all_commits)
    if current == "closed":
        improvement_checks(r, True, all_commits)
    hygiene(r, all_commits)
    if token and repo:
        pull_request_checks(r, token, repo, base)
    c = r.counts()
    label = {"setup": "Before the build (kick-off Mon 7 Dec)", "closed": "After the improved submission deadline"}.get(
        current, STAGE_NAMES.get(current, current))
    stage = (f"## Stage\n\nToday is {now:%a %d %b %Y, %H:%M} IST. Where the build should be: **{label}**.\n"
             f"Automatic checks: {c['PASS']} pass, {c['FAIL']} fail, {c['WARN']} warn. "
             "FAIL means a gate that has closed is missing something. WARN means due soon, or worth a second look.\n")
    return stage + "\n## Gate checks\n\n" + r.markdown() + "\n## Snapshot\n\n" + snapshot(all_commits), c


def main():
    ap = argparse.ArgumentParser(description="Strict PM review for Build 3")
    ap.add_argument("--dry-run", action="store_true", help="print the comment instead of posting it")
    ap.add_argument("--no-llm", action="store_true", help="skip the model, show only the automatic checks")
    ap.add_argument("--date", help="pretend it is this time in IST, for testing: YYYY-MM-DDTHH:MM")
    a = ap.parse_args()
    now = datetime.strptime(a.date, "%Y-%m-%dT%H:%M").replace(tzinfo=IST) if a.date else datetime.now(IST)
    global NOW
    NOW = now

    token = os.environ.get("GITHUB_TOKEN", "").strip()
    repo = os.environ.get("GITHUB_REPOSITORY", "").strip()
    base = os.environ.get("GITHUB_API_URL", "https://api.github.com").rstrip("/")
    all_commits = commits()
    report, counts = build_report(now, all_commits, token, repo, base)

    if a.no_llm:
        verdict, note = None, "Model skipped (--no-llm)."
    else:
        verdict, note = ask_model(report)
    body = f"**PM review, {now:%a %d %b %Y}**\n\n" + report
    body += "\n## PM verdict\n\n" + (verdict if verdict else f"_{note}_") + "\n"
    if verdict:
        body += f"\n_{note}. Advisory only: the PM carries no marks. Answer its questions in this issue._\n"
    run_url = os.environ.get("GITHUB_SERVER_URL", "") and os.environ.get("GITHUB_RUN_ID", "")
    if run_url:
        body += f"\n[Workflow run]({os.environ['GITHUB_SERVER_URL']}/{repo}/actions/runs/{os.environ['GITHUB_RUN_ID']})\n"

    if a.dry_run or not (token and repo):
        if not a.dry_run:
            print("No GITHUB_TOKEN or GITHUB_REPOSITORY, so printing instead of posting.\n", file=sys.stderr)
        print(body)
        return
    number = post_comment(token, repo, base, body)
    print(f"Posted to issue #{number}: {counts['PASS']} pass, {counts['FAIL']} fail, {counts['WARN']} warn.")


if __name__ == "__main__":
    main()
