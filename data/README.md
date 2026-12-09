# Data

| Path | Who makes it | In git? | What it is |
|---|---|---|---|
| `raw/` | `client/build_data.py` | No | The public sources as downloaded: Banking77 train and test, CLINC150 |
| `frozen_test.csv` | `client/build_data.py` | Yes | 3,380 messages: all 3,080 Banking77 test messages and 300 CLINC150 out-of-scope messages. Columns: id, text, queue, intent, source |
| `field_a.csv` | `client/build_data.py` | Yes | Field sample A: 360 CLINC150 banking and card messages mapped to the bank's queues |
| `oos_val.csv`, `oos_train.csv` | `client/build_data.py` | Yes | 100 out-of-scope messages each, for validation and, if you choose, training |
| `splits/train.csv`, `splits/val.csv` | Your team | Yes | Your fixed, leak-free split of Banking77 train; validation includes `oos_val.csv`; both carry an id column |
| `field_b.csv` | Your team | Yes | Field sample B (below) |

## Rules

1. **Never train or tune on `frozen_test.csv`, `field_a.csv` or `field_b.csv`.** `accept.py leaks` checks that no field sample text appears in your training file.
2. **The frozen test labels are public**, because Banking77 is public. "Frozen" means discipline you can prove: one official run per system at `v1-freeze`, one at `v2-improved`, and every run in `results/test_runs.log`.
3. **Commit your split at Stage 1** (Mon 7 Dec, 23:59 IST) and do not change it after the Stage 2 gate (Tue 8 Dec, 23:59 IST). Requirement R1 checks this from your history.
4. **Do not edit the built files.** If `client/build_data.py` reports a mismatch, rebuild; if it still fails, tell your TA.

## Field sample B

Field sample B tests the client's third claim with real people's writing. It is never used for training.

- **Size:** 40 messages (30 for a team of three); each member gathers 10.
- **Who writes them:** people outside your team, such as family, friends or people in other cohorts. Ask each person to write the message they would send their bank's support about a real kind of problem. Indian context is welcome: UPI, rupees, KYC, Hinglish.
- **Privacy:** remove names, phone numbers, account or card numbers and any other personal detail before a message enters the file. Ask writers to invent details.
- **Labelling:** two members label every message independently against `client/queues.md`, without seeing each other's labels. Labels are one of the seven queues or OUT_OF_SCOPE.
- **File format:** `id,text,label_1,label_2,queue` with ids `B01`, `B02` and so on. The `queue` column holds the label you settle on; write in your README how you settled disagreements.
- **Agreement:** `python client/accept.py agree --file data/field_b.csv`.
