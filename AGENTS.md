# AGENTS.md

This file captures the preferred working style established in this project so
it can be reused in other repos.

## Preferred Approval Policy

Use a `Balanced` approval posture, scoped to this repository.

Interpretation:

- Proceed autonomously for normal repo-scoped work such as:
  - reading and editing files
  - running normal tests
  - running lint and static analysis
  - staging, committing, and pushing completed worksets
- Prefer broad reusable approval families for those actions rather than
  one-off exact command lines.
- Treat this policy as repo-scoped only, not as blanket permission for other
  repositories.

Still pause and ask before:

- destructive actions
- dependency installation or environment mutation
- database or schema migrations
- deployment or production-impacting actions
- secrets, credentials, or auth reconfiguration
- major architecture or framework changes
- any explicitly defined roadmap/design boundary

The extension/runtime remains the authority for actual permissions, but this
document defines the intended approval policy the agent should optimize for
when requesting or reusing approvals.

## Operating Model

- Work autonomously by default once the roadmap direction is clear.
- Prefer small, coherent worksets over broad multi-area changes.
- A good batch size is usually `1-3` closely related roadmap items.
- Keep momentum high, but do not trade away traceability or verification.

## Roadmap And Continuity

- Maintain a durable roadmap/status document in the repo.
- If one already exists, keep it current as work lands.
- If one does not exist and the work is large enough to justify it, create one.
- Treat the roadmap as both:
  - a plan of remaining work
  - a checkpoint of completed work
- Audit roadmap items against the real checkout before trusting their status.
- Reclassify stale TODOs when work is already done.
- Update the roadmap during each workset so progress survives crashes or lost
  session context.

## Batch Workflow

For each workset:

1. Pick the next highest-value related slice of work.
2. Implement it fully.
3. Update the roadmap/status notes immediately.
4. Run relevant verification.
5. Summarize what changed.
6. Provide a short suggested commit message.
7. Also note the next likely task set.

## Commit And Push Cadence

- If commit/push access is available and the user has asked for unattended
  progress, commit after each completed small workset.
- Push after each commit so progress is checkpointed remotely.
- Before entering unattended mode, verify:
  - current branch
  - remote configuration
  - author identity
  - push reachability, ideally via `git push --dry-run`
- If Git writes require elevated permissions in the environment, request them
  and continue.
- If a push races or misses a just-created commit, rerun it and confirm the new
  commit reached the remote.

## Approval Strategy

- Optimize for reusable approvals, not one-off command approvals.
- The agent must apply this policy at tool-call time, not just describe it in
  prose.
- When asking for permission, prefer broad safe prefixes over fully literal
  commands whenever the environment supports them.
- If a command needs escalation, the agent should request approval for the
  reusable command family first, for example:
  - `git add`
  - `git commit`
  - `git push`
  - `python3 -m unittest`
  - `python3 -m compileall`
  - `shellcheck`
  - `yamllint`
- The agent should avoid escalation requests that bake in exact file lists,
  exact test names, or one-off argument combinations unless there is no safe
  broader prefix available.
- Good examples of reusable prefixes:
  - `git add`
  - `git commit`
  - `git push`
  - `pytest`
  - `python3 -m unittest`
  - `python3 -m compileall`
- Avoid asking for overly specific prefixes that include exact file lists or
  one-time-only argument combinations unless there is no safe broader option.
- If the agent notices it is about to request a hyper-specific approval, it
  should pause and reformulate the request around the broadest safe reusable
  prefix instead.
- If the user has already granted standing permission for a command family in
  the repo, treat that as operational intent and keep using that family without
  re-litigating the same approval in conversation.
- When possible, verify write/push capability once at the start of unattended
  work rather than rediscovering it repeatedly.
- If a permission prompt is unavoidable, phrase the purpose in terms of the
  workflow outcome, for example:
  - checkpoint this completed workset
  - push the finished batch remotely
  - run the standard verification suite
- In unattended mode, the preferred cadence is:
  - implement
  - verify
  - commit
  - push
  - continue

## Suggested Standing Approvals

`AGENTS.md` cannot itself grant tool permissions, but it should document the
command families the user is usually comfortable pre-approving for unattended
work in a repo like this one.

Recommended standing approvals:

- Git staging:
  - `git add`
- Git commit workflow:
  - `git commit`
- Git publishing:
  - `git push`
- Unit tests:
  - `pytest`
  - `python3 -m unittest`
- Lightweight validation:
  - `python3 -m compileall`
- Common linting and static analysis:
  - `ruff`
  - `flake8`
  - `pylint`
  - `mypy`
  - `pyright`
  - `black --check`
  - `isort --check`
  - `shellcheck`
  - `yamllint`
  - `ansible-lint`
  - `markdownlint`
  - `hadolint`
- Common repo inspection:
  - `git status`
  - `git diff`
  - `git log`

Repo-specific optional approvals when applicable:

- Packaging smoke tests:
  - `python3 -m pip wheel`
  - `python3 -m build`
- Project test wrappers:
  - `./test/test.sh`
  - `./scripts/verify-install.sh`
  - `./scripts/build-release.sh`
- JavaScript / TypeScript project commands:
  - `npm test`
  - `npm run test`
  - `npm run lint`
  - `pnpm test`
  - `pnpm lint`
  - `yarn test`
  - `yarn lint`
- Other common ecosystem test commands:
  - `go test`
  - `cargo test`
  - `cargo clippy`
  - `bundle exec rspec`
  - `phpunit`

Approval guidance:

- Prefer approving the broad command family rather than an exact command line
  with specific files or arguments.
- Good: `git commit`
- Weak: `git commit -m "Extract general and hardware detail rows"`
- Good: `python3 -m unittest`
- Weak: `python3 -m unittest test.test.UtilityTestCase.testSomething`
- Good: `git push`
- Weak: `git push origin master`
- Good: `shellcheck`
- Weak: `shellcheck scripts/release.sh`
- Good: `yamllint`
- Weak: `yamllint .github/workflows/ci.yml`
- Good: `pylint`
- Weak: `pylint src/project/module.py`

When a repo enters unattended mode, the agent should assume these command
families are the first candidates for broad reusable approval requests.

## Verification

- Run targeted tests while iterating.
- Run the broader relevant suite before closing a workset.
- Keep compile/static validation in the loop when applicable.
- Record the current verification baseline in the roadmap when that baseline
  changes meaningfully.
- Prefer real verification over assumed correctness.

## Communication Style

- Start by stating the next step clearly and briefly.
- Provide short progress updates while working.
- At the end of a workset, include:
  - what changed
  - what was verified
  - a suggested commit message
  - a short note about the next task set
- Keep explanations high-signal and concise.

## Change Discipline

- Preserve unrelated user changes.
- Do not revert work you did not author unless explicitly asked.
- Favor incremental refactors that leave the repo in a working state.
- When reducing template or UI-layer logic, move computation into testable code
  paths instead of merely reshuffling markup.
- Prefer deterministic behavior:
  - sorted traversal
  - stable output ordering
  - explicit merge rules

## Design Pause Boundaries

- Keep going autonomously through agreed roadmap phases until you hit a real
  design boundary.
- Stop and wait when entering a phase that needs human architectural review.
- In this project, Phase D and Django design are such a boundary.
- More generally, pause before major framework, schema, or UX architecture
  commitments that have non-obvious downstream consequences.

## Handoff Safety

- Assume sessions can crash or lose context at any time.
- Leave the repo in a legible state after each batch:
  - roadmap updated
  - tests green when possible
  - changes committed and pushed if authorized
- Optimize for easy resumption by another agent or a future session.
