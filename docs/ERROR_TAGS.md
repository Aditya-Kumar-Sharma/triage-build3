# Cause tags for the error sheet

Requirement R5 asks you to read 30 validation misroutes, tag each by its cause, and make one change because of what the tags show. Use the tags below so that the team counts the same thing. Give each row one main tag; put a second cause in the note column.

| Tag | Use it when |
|---|---|
| `label_noise` | The gold label looks wrong when you check it against `client/queues.md` and the map |
| `two_queues` | A careful person could defend two queues for this message |
| `map_disagreement` | The label follows the official map, but the map itself looks wrong for this message (consider a change request) |
| `unseen_word` | A word that decides the meaning never appears in training: a brand, a payment system, slang, a spelling |
| `negation` | The meaning turns on not, never, didn't or no |
| `two_requests` | The message asks for two different things |
| `too_short` | Too few words to decide, such as "card" or "help" |
| `oos_as_banking` | A message that is not about banking was routed to a queue |
| `fraud_signal_missed` | A message that reports possible fraud went to a non-fraud queue |
| `other` | None of the above; explain in the note |

## How to fill the sheet

1. Export the misroutes of your current best system on validation: auto-routed messages whose predicted queue differs from the gold queue. Sort them by confidence, highest first, and take 30 with a fixed rule that you write down (for example the 30 most confident misroutes).
2. Two members tag each row independently, then agree a final tag. Put the second member's name in the reviewer column.
3. Fill every column. A blank cause tag counts as an unread row.

## How to choose the one change

1. Count the tags.
2. Price them. A tag that hides fraud messages costs far more in the client's money than a tag that swaps two ordinary queues, so the most frequent tag is not automatically the one to fix.
3. Pick one change that targets the costliest tag you can act on this week. Before you run it, write down which number should move and by how much.
4. Run it on validation, then record the before and after numbers, their result files and your prediction in `docs/DECISIONS.md`.
5. If the number did not move as predicted, record that too. A change that failed for a reason you can explain is evidence, and it counts.
