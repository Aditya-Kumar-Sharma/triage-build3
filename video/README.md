# Team videos

Your team commits two videos to this folder.

| Video | File | Length | Due | Requirement |
|---|---|---|---|---|
| Main video | `video/main.mp4` | 8 to 10 minutes | Wed 9 Dec 2026, 23:59 IST, with the Stage 3 gate | R9 |
| Top-up video | `video/topup.mp4` | about 3 minutes | Sun 13 Dec 2026, 23:59 IST | R10 |

## The main video

The main video shows the system as it stands at the Stage 3 gate, so every number in it comes from validation or the field samples. The frozen test has not been run yet.

Every member has a chapter and explains their own part: what they built, one decision they took and the number behind it, and one limitation. A member who does not appear has no chapter to be credited for.

| Chapter | Content | Rough length |
|---|---|---|
| 1 | The client's problem in its money: the five terms and what a fraud message in a wrong queue costs | 1 min |
| 2 | Data, split and the leak check | 1 to 2 min |
| 3 | Keyword router and baseline, and how the operating point was chosen | 1 to 2 min |
| 4 | The neural model, its loss curve and stopping rule, and how it compares at its own threshold | 1 to 2 min |
| 5 | Field samples A and B, the labellers' agreement, and what the samples say about the client's third claim | 1 to 2 min |
| 6 | Where you stand against the terms on validation, what the misroutes read so far suggest, and the change you plan for Thursday | 1 min |

Assign chapters to members to match their roles; a team of three merges two chapters. Each member can record their own chapter as soon as their part is merged, and one member joins the chapters into one file.

## The top-up video

The top-up shows what improved meaningfully since the main video: technically, architecturally, in how the system handles the bank's business, or in any other way that matters to the bank. For each improvement, show:

1. What changed, and the evidence that led to it: the error sheet, a field sample, a term you were failing, or feedback from the presentation.
2. The number before and after, read from committed result files.
3. The commits that hold the change, and the member who made it.

Close with your frozen-test verdict at `v1-freeze`, read from `results/final/`.

A change made after the freeze is measured on validation and the field samples. The frozen test runs again only at `v2-improved`, so the top-up never needs a new frozen-test run.

## Record, compress and commit

1. Record screen and voice together, and show the terminal, the files and the charts you are talking about.
2. Compress to below 50 MiB, which keeps GitHub from warning about the file:

   ```
   ffmpeg -i raw_recording.mp4 -vf "scale=-2:720" -c:v libx264 -crf 28 -preset slow -c:a aac -b:a 96k video/main.mp4
   ```

   Use `video/topup.mp4` as the last argument for the top-up. Check the size with `ls -lh video/`. If it is still above 50 MiB, raise `-crf` to 30 or 32 and run again.
3. Commit and push each file once, with git. Every committed version stays in the history, so commit the final cut only. Browser uploads on GitHub stop at 25 MiB, so do not use the web page for these files.
4. In the README's Videos section, write the chapter start times and the member for each chapter of the main video, and the commits behind each change in the top-up.
