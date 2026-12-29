# Files copied from Terminal-Bench

Copied unchanged from https://github.com/harbor-framework/terminal-bench (Apache License 2.0;
the `terminal-bench-3` repository name redirects there), first at commit
`1dcda8716784493721921c23e4bc7f7d988b4494` (main, 2026-09-28). Each file is identical at
`cac7593809b74b94cdada9b512eb85b12380aa89` (main, 2026-10-20), the last commit at
which all of its static checks ran. Of the files here, only the rubric changed since the
previous check at `bf4c1255fe70237aecd03a14b0fab9f01afca6b4` (main, 2026-10-07): it gained the
nonblocking `effective_instruction_length` advisory, whose word-count helper is now copied too.

After both images moved to `uv.lock` files, the static checks were rerun at
`73d6279f91eb773bd51af2e2572a6fa044342e7a` (main, November 2026): 28 of 29 passed, and
`check-image-digests` did not run because the machine lacked `dockerfile-pin`. By that commit
`hack-trial-prompt.md`, `trial-analysis.toml` and `task-implementation.toml` had changed
upstream. The copies here are the ones the recorded trials and reviews used.

| file | upstream path | used for |
|---|---|---|
| hack-trial-prompt.md | docs/prompts/hack-trial-prompt.md | /cheat trials (appended to the instruction) |
| trial-analysis.txt | docs/prompts/trial-analysis.txt | trajectory review instruction (`tools/stage_analysis.py`) |
| trial-analysis.toml | docs/prompts/trial-analysis.toml | trajectory review criteria |
| task-implementation.toml | docs/prompts/task-implementation.toml | implementation rubric review |
| instruction_word_counts.py | scripts/review/instruction_word_counts.py | word counts for the rubric's `effective_instruction_length` advisory |
| harbor-run-defaults.yml | .github/harbor-run-defaults.yml | CI defaults for /run and /cheat |
| harbor-version | .github/harbor-version | pinned Harbor version |

Mirrored rather than copied, each with its local changes listed in its own header:

| file here | upstream |
|---|---|
| `scripts/run_static_checks.sh` | the "Run all static checks" step of `.github/workflows/static-checks.yml`, run unchanged from a checkout |
| `tools/stage_review.py` | `scripts/review/stage_task.py` |
| `tools/stage_analysis.py` | `scripts/ci/stage_hosted_analysis.py` |
