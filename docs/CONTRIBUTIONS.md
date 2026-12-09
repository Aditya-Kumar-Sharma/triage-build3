TEMPLATE: delete this line when you fill this file.

# Who did what

Marks are individual. Each member's marks rest on that member's own commits, reviews, answers and chapter in the main video. A member whose contribution is thin can score lower than the team. This file is the map that points to that evidence; the evidence itself is the git history.

## Rules every member follows

1. Commit under your own GitHub account, with the name and email of that account.
2. Every change lands through a pull request reviewed by a named teammate. Nobody merges their own pull request.
3. Work done in a pair carries a `Co-authored-by:` line in the commit message for the second person.
4. Every member has a chapter in the main video and explains their own part in it.
5. Any member may be asked about any part of the project, so read every pull request your team merges.

## Roles

| Role | Owns in code | Owns as a decision |
|---|---|---|
| Data and Evaluation Owner | `src/data.py`, the split, the leak check, the final frozen-test runs | What counts as a fair test |
| Baseline and Operating-Point Owner | `src/baseline.py`, the trade-off chart | The threshold and any fraud rule |
| Neural Model Owner | `src/neural.py`, the loss log and curve | The stopping rule and the model choice |
| Product and Field Owner | `src/predict.py`, field sample B scoring, the cost chart, `docs/PRD.md` | Whether to ship, in the client's money |

Team of three: there is no Product and Field Owner. The PRD goes to the Data Owner, `src/predict.py` to the Baseline Owner and the cost chart to the Neural Owner, and all three gather field sample B, which has 30 messages.

## Members

Copy one block per member. Each member fills and commits their own block.

### <Name> (<GitHub handle>)

| Field | Entry |
|---|---|
| Role | |
| Files I own | |
| Pull requests I authored | <#n, #n> |
| Pull requests I reviewed | <#n, #n> |
| Decisions I own | <DEC-00n, DEC-00n> |
| The one number I will defend, and its file | |
| My chapter in the main video (start time) | |

### <Name> (<GitHub handle>)

| Field | Entry |
|---|---|
| Role | |
| Files I own | |
| Pull requests I authored | |
| Pull requests I reviewed | |
| Decisions I own | |
| The one number I will defend, and its file | |
| My chapter in the main video (start time) | |

### <Name> (<GitHub handle>)

| Field | Entry |
|---|---|
| Role | |
| Files I own | |
| Pull requests I authored | |
| Pull requests I reviewed | |
| Decisions I own | |
| The one number I will defend, and its file | |
| My chapter in the main video (start time) | |

### <Name> (<GitHub handle>)

| Field | Entry |
|---|---|
| Role | |
| Files I own | |
| Pull requests I authored | |
| Pull requests I reviewed | |
| Decisions I own | |
| The one number I will defend, and its file | |
| My chapter in the main video (start time) | |
