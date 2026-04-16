# AGENTCRASH.md

This file is a lightweight playbook for creating a crash-recovery checkpoint
when there is concern that the Codex extension may restart and lose context.

## When To Create A Checkpoint

Create a checkpoint when:

- a long autonomous work session is underway
- the user mentions concern about crashes or lost context
- a large repo/workspace change is about to happen
- a major milestone has just been reached and should be preserved

## What To Update Before A Checkpoint

1. Update the main roadmap/status document for the repo.
2. Make sure completed work is reflected there accurately.
3. Record the latest meaningful verification baseline if it changed.
4. Note the next likely task set so work can resume cleanly.

## What To Include In A Crash-Recovery Note

If a repo-specific crash note is needed, keep it short and durable:

- where the roadmap of record lives
- current branch
- expected commit/push cadence
- major stop boundaries
- current verification baseline
- immediate next task

Do not rely on fragile details that will quickly go stale if they can instead
be read from the roadmap or Git history.

## Preferred Recovery Procedure

If Codex crashes and restarts:

1. Read the repo roadmap/status document first.
2. Read this file or any repo-specific crash note if present.
3. Check `git status --short`.
4. If the worktree is clean, continue with the next roadmap item.
5. If the worktree is dirty, inspect the partial workset, verify it, and
   update the roadmap before continuing.

## Checkpoint Workflow

When setting a durable checkpoint:

1. finish a coherent small workset if possible
2. update the roadmap
3. run relevant verification
4. commit
5. push
6. leave a short note about the next task set

## Approval Guidance

Prefer broad reusable approval families for checkpointing work:

- `git add`
- `git commit`
- `git push`

Avoid hyper-specific chained approval prompts when checkpointing.
