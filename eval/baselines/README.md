# Baselines

Each `scorecard-<UTC-timestamp>.json` is a frozen run of the eval harness
against the current golden dataset and current agent fixtures.

To regression-test a change to the agent (new prompt, new model, new context):

```bash
# 1. Capture today's scorecard as the baseline
python3 eval/runners/run_eval.py
# note the path printed at the end, e.g. eval/baselines/scorecard-20260101T000000Z.json

# 2. Make a change to agent prompts / context / model

# 3. Re-run the harness, comparing against the baseline
python3 eval/runners/run_eval.py --baseline eval/baselines/scorecard-20260101T000000Z.json
```

The diff output shows per-story score deltas and the overall trend.

## What goes in version control

- The baseline you have agreed is "the bar to beat" — typically the most
  recent green run on `main`. Commit it as `baseline-current.json` and
  symlink or copy from a dated file.
- Dated scorecards from PR runs do **not** need to be committed; CI uploads
  them as artifacts.

## Promotion rule

A baseline is promoted only when:
- Every story scores ≥ the previous baseline (no regressions), AND
- The average weighted total improves by ≥ 1 point, OR a human sign-off
  records why a flat-average promotion is justified (e.g., new harder
  stories were added).
