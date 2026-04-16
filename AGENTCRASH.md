# AGENTCRASH.md

This file is a crash-recovery checkpoint for Codex work in this repository.
Use it to rehydrate context quickly if the extension crashes, loses thread
history, or restarts mid-session.

## Repo Status

- Repository: `ansible-cmdb`
- Branch: `master`
- Recent autonomous workflow is commit-after-workset and push-after-commit
- `FUTURE.md` is the primary roadmap and status document and should be trusted
  over missing chat history

## Working Agreements

- Work autonomously in small, coherent batches.
- Update `FUTURE.md` as each workset lands so progress survives crashes.
- After each workset:
  - summarize changes
  - report verification
  - provide a suggested commit message
  - note the next likely task set
- Commit and push after each completed workset when possible.
- Stop and wait if work reaches `Phase D` / Django design, because the user
  wants to review Django direction together at that boundary.

## Approval / Tooling Expectations

- Approval posture: balanced and repo-scoped.
- Prefer broad reusable approval families:
  - `git add`
  - `git commit`
  - `git push`
  - `python3 -m unittest`
  - `python3 -m compileall`
- Avoid hyper-specific approval prompts that embed exact file lists or exact
  command chains.
- Do not chain `git add && git commit` or parallelize `commit` and `push`.

## Current Roadmap State

At the time this file was updated:

- `Reduce logic embedded in Mako templates` is complete.
- `Improve dynamic inventory support` is still partially completed, but has had
  several recent compatibility improvements.
- Later architecture phases for normalization, PostgreSQL, and Django are still
  not started.

## Recent Completed Work

Recent work landed includes:

- presenter-driven cleanup across HTML and Markdown templates
- GitLab-friendly heading anchors in `FUTURE.md`
- support for non-executable Python dynamic inventory scripts
- JSON structured inventory fallback without `ansible-inventory`
- YAML structured inventory fallback without `ansible-inventory`
- top-level `all` group handling improvements in structured inventory parsing

## Latest Verification Baseline

These were the latest known-green checks when this file was updated:

- `PYTHONPATH=src python3 -m unittest discover -s test -p '*.py'` -> 62 tests pass
- `python3 -m compileall src` -> passes

If this file is older than the latest commit, re-check `FUTURE.md` first.

## Immediate Next Work

If the conversation is lost, the most likely next task is:

- reassess `Improve dynamic inventory support` in `FUTURE.md`
- decide whether one more small compatibility slice is warranted, or whether
  the remaining items should be reframed as future Ansible-Python-API /
  broader real-world validation work rather than Phase 1 blockers

## Pending User-Requested Follow-Up

The user wants a future styling pass for the shipped HTML templates so they use
the WHOI color palette and fonts.

Important constraint:

- do not start that styling work until the user adds the WHOI AI BrandKit to
  the workspace

Related roadmap item:

- see `FUTURE.md` entry: `Align HTML templates with WHOI brand kit`

## Recovery Procedure

If Codex crashes and restarts:

1. Read `FUTURE.md` for the current roadmap and task statuses.
2. Read this file for workflow expectations and recent context.
3. Check `git status --short`.
4. If the worktree is clean, continue with the next roadmap item.
5. If the worktree is dirty, inspect whether the changes are a partial
   workset, verify them, then update `FUTURE.md` before proceeding.
