# ansible-cmdb Future Work Report

Generated from a local code review of this checkout plus a pass across the public GitHub issue and PR backlog for `fboender/ansible-cmdb` on 2026-04-15.

Update: since this report was first written, issue `#232` has been addressed in
the parser and issue `#230` now has an implementation path via the
`--exclude-vars` CLI option.

## Scope

This report focuses on goal 1:

- clean up the existing codebase
- address reasonable outstanding issues
- improve support for modern Python and modern packaging

It also keeps goal 2 in mind:

- avoid choices that make a future Django-backed, database-driven UI harder

## How this review was done

I reviewed the core code paths, packaging, templates, docs, and tests in this repository, and I checked the current open GitHub issues and PRs for maintenance-relevant work.

Concrete local checks run:

- `python3 --version` -> Python 3.12.3
- `python3 -m compileall src` -> passes, but emits a regex `SyntaxWarning`
- `python3 src/ansible-cmdb.py --version` -> fails immediately on `ModuleNotFoundError: No module named 'imp'`
- `PYTHONPATH=lib:src python3 src/ansible-cmdb.py --version` -> still fails on removed stdlib module `imp`
- `PYTHONPATH=lib:src python3 -m unittest discover -s test -p '*.py'` -> fails because `test/test.py` imports `imp`

## Executive Summary

The project is still very recoverable, but it is sitting at an awkward boundary between a Python 2/early Python 3 utility and a modern Python package.

The biggest maintainability problems are:

1. Python 3.12 compatibility is currently broken.
2. Packaging is legacy and brittle.
3. Inventory parsing is only partially compatible with modern Ansible inventory behavior.
4. The rendering layer contains brittle assumptions and user-visible bugs.
5. The test suite is too small and currently broken on modern Python.
6. The codebase mixes data acquisition, merge semantics, and presentation too tightly for an easy Django transition.

My recommendation is to treat this as a staged modernization:

1. Restore a healthy Python 3.12+ baseline.
2. Fix packaging and CLI installation behavior.
3. Improve parser correctness and template robustness.
4. Introduce a structured internal data model that can feed both static templates and a future Django app.

## Priority Plan

### P0: Restore basic viability on modern Python

These are the items I would do first because they block normal use, testing, and release work.

#### 1. Replace all `imp` usage

Confirmed breakage:

- `src/ansiblecmdb/render.py:2` imports `imp`
- `src/ansiblecmdb/render.py:70` calls `imp.load_source`
- `test/test.py:3` also imports `imp`

On Python 3.12, that prevents startup and test execution.

Proposal:

- replace `imp.load_source()` with `importlib.util` / `importlib.machinery`
- remove `imp` from tests entirely
- add CI coverage for Python 3.12 and 3.13

GitHub alignment:

- open issue: `#259`
- open PR: `#260`

Recommendation:

- merge or reimplement PR `#260`
- do not leave this as a report-only item; it is the single clearest must-fix

#### 2. Modernize packaging and installation

Current problems:

- `setup.py` still uses `distutils.core` at `setup.py:5`
- versioning comes from `src/ansiblecmdb/data/VERSION` at `setup.py:13-15`
- the install path is built around `data_files` and a shell wrapper at `setup.py:45-56`
- the wrapper script in `src/ansible-cmdb` tries to discover Python manually and assumes layouts that often do not hold in virtualenvs or symlinked installs

This matches multiple open issues:

- issue `#190`: wrapper breaks in pipsi/venv-style installs
- issue `#251`: packaging/versioning breaks with newer Python packaging
- issue `#261`: missing dependency / install layout problems inside containerized environments

Proposal:

- add `pyproject.toml`
- move to `setuptools`-only packaging
- install the CLI via `console_scripts`
- stop relying on the shell wrapper for normal installs
- keep package data inside the package instead of depending on `data_files`
- move versioning to SCM-based tags or a single package metadata source

GitHub alignment:

- open PR `#191` is directionally correct: entry points instead of custom wrapper
- open PR `#255` is directionally correct: PEP 517/518 support and packaging cleanup
- open PR `#240` is a narrow wrapper fix, but the larger fix is to retire the wrapper for packaged installs

Recommendation:

- use `#191` and `#255` as the baseline
- do not spend time polishing the wrapper as the primary delivery path
- if the wrapper is kept for repo-local execution, keep it tiny and explicitly unsupported for packaged installs

#### 3. Rebuild the test harness so it works on supported Python

Current problems:

- `test/test.py` imports `imp` at `test/test.py:3`
- test execution depends on direct `sys.path` mutation at `test/test.py:6-7`
- `test/test.sh` still hardcodes `python2`
- there is no modern test runner or matrix

Proposal:

- standardize on `pytest` or at least modern `unittest` discovery
- remove Python 2-only assumptions
- run tests from installed package and editable install
- split tests into parser, render, CLI, and packaging coverage

Minimum new regression tests:

- startup/version on Python 3.12+
- `--limit` parsing with comma delimiters
- `[group:vars]` parsing with comments and quoted content
- dynamic inventory with children
- split templates output directory behavior
- template rendering with partial/missing facts

### P1: Fix correctness bugs in parsing and merging

#### 4. Fix `--limit` parsing to support commas correctly

Current code:

- `src/ansiblecmdb/ansible.py:67-87`

Observed behavior:

- `web,db` parses as a single include token
- `web:db,!prod` parses incorrectly as `db,!prod`

This directly matches issue `#264`.

Proposal:

- implement Ansible-compatible pattern tokenization for `,` and `:`
- add tests for include and exclude combinations
- avoid reimplementing the whole Ansible grammar if the Ansible API is adopted

#### 5. Fix parser handling of comments and `:vars` sections

Current problems:

- `src/ansiblecmdb/parser.py:168-192` treats `[group:vars]` entries in a non-Ansible-compatible way
- `src/ansiblecmdb/parser.py:190` calls `shlex.split()` on whole `:vars` lines
- comments with quotes can blow up parsing; I reproduced this with a line containing `# don't`

This matches:

- issue `#232`
- open PR `#214`

Recommendation:

- merge or reimplement PR `#214`
- add comment-stripping tests and quoted-string cases

#### 6. Stop using nondeterministic traversal order

Current examples:

- `src/ansiblecmdb/ansible.py:119`
- `src/ansiblecmdb/ansible.py:136`
- `src/ansiblecmdb/ansible.py:171`
- `src/ansiblecmdb/ansible.py:186`
- `src/ansiblecmdb/ansible.py:241`

Today the code uses `os.listdir()` / `os.walk()` order directly, so merge order depends on filesystem behavior. That is risky for:

- host_vars precedence
- group_vars precedence
- multi-file inventory directories
- reproducible outputs

Proposal:

- sort all directory traversal explicitly
- document precedence
- add regression tests around inventory directory merge order

This also matters for a future database ingest pipeline because deterministic ordering makes provenance and debugging much easier.

#### 7. Fix deep merge semantics

Current code:

- `src/ansiblecmdb/util.py:13-50`

Confirmed bug:

- if a target key already holds a scalar or dict and a later source provides a list, `deepupdate()` calls `.extend()` blindly
- I reproduced this locally; it raises `AttributeError`

This lines up with issue `#210`.

Proposal:

- define explicit merge rules by type pair instead of assuming shape compatibility
- treat incompatible types as overwrite, not `.extend()`
- add tests for scalar/list, dict/list, list/set, and nested mismatches

For Django-readiness, this merge policy should become explicit and testable, because later we will want provenance-aware merges rather than accidental structure coercion.

#### 8. Improve dynamic inventory support

Current problems:

- `src/ansiblecmdb/ansible.py:308-312` executes dynamic inventory scripts directly; that depends on the script shebang and environment
- `test/f_inventory/dyninv.py` starts with `#!/usr/bin/python`, which already breaks on systems without that path
- `src/ansiblecmdb/parser.py:402-430` parses dynamic inventory groups but does not handle `children`

I confirmed that `DynInvParser` preserves `marietta` and `5points` membership but does not propagate those hosts into parent group `atlanta`.

Proposal:

- stop treating "executable file" as the whole dynamic inventory story
- prefer the Ansible Python API for inventory resolution when available
- if the legacy path remains, extend the dynamic parser to honor `children`

GitHub alignment:

- issue `#154` YAML inventory
- issue `#224` constructed inventory
- open PR `#215` Ansible API inventory parsing
- open PR `#204` YAML inventory via `ansible-inventory`

Recommendation:

- long term: prefer the Ansible Python API over homegrown parsing
- short term: fix direct parser gaps and stop relying on script executability as the only discriminator

### P1: Harden rendering and template behavior

#### 9. Make the rendering layer robust to partial facts

Current code:

- `src/ansiblecmdb/data/tpl/html_fancy_defs.html:876-883` accesses `net['network']` directly once `'address' in net`

That is almost certainly the root cause behind issue `#257`, where some VMware facts render partially and then fail with `KeyError: 'network'`.

Proposal:

- never index optional fact keys directly in templates
- move fact normalization into Python before render time
- make templates consume a normalized view model instead of raw Ansible facts

This is important for goal 2: the future Django app should not depend on Mako templates being the first place where data normalization happens.

#### 10. Fix split-output templates to stop hardcoding `cmdb/`

Current code:

- `src/ansiblecmdb/data/tpl/html_fancy_split.py:10-11`
- `src/ansiblecmdb/data/tpl/html_fancy_split.py:21`
- `src/ansiblecmdb/data/tpl/html_fancy_split.py:29`
- `src/ansiblecmdb/data/tpl/markdown_split.py` has the same pattern

The split templates ignore any destination argument and always write into `cmdb/`. This is a longstanding UX trap and likely tied to issue `#250`.

Proposal:

- introduce an explicit output-dir parameter
- stop interpreting extra positional arguments as fact dirs for split-template use cases
- document split-output usage clearly

#### 11. Fix `local_js=1` asset handling

Current code:

- `src/ansiblecmdb/data/tpl/html_fancy.tpl:20-23`
- related split templates do the same

Using `file://` paths into the installed package makes the generated HTML non-portable. That matches issue `#202`.

Proposal:

- copy JS/CSS/image assets into the output directory for split output
- for single-file HTML, either inline minimal assets or emit a sibling asset directory
- stop pointing generated artifacts back at the install path

#### 12. Reduce logic embedded in Mako templates

The HTML templates are doing too much:

- business logic
- normalization
- UI rendering
- data extraction from raw nested facts

There are also smaller correctness problems:

- `src/ansiblecmdb/data/tpl/html_fancy_defs.html:96` compares `type(k) == "str"`, which is always false; that means the intended `ansible_` prefix stripping branch never triggers
- `src/ansiblecmdb/data/tpl/html_fancy.tpl:33` says `"Host overview"` while scroll JS resets it to `"Host Overview"` at line 62; that matches PR `#248`

Proposal:

- move computed columns and normalization into Python helpers
- keep templates mostly declarative
- add a thin presenter layer that can later be reused by Django serializers/views

### P2: CLI and code health cleanup

#### 13. Split CLI from library code cleanly

Current state:

- almost all CLI behavior lives in `src/ansible-cmdb.py`
- `parse_user_params()` at `src/ansible-cmdb.py:125-140` ignores its parameter and reaches into global `options.params`

Proposal:

- move CLI entry logic into `ansiblecmdb.cli`
- use `argparse`
- make parsing helpers pure functions

This is also the right move if we later want:

- a Django management command
- a REST ingest command
- reusable library APIs

#### 14. Remove Python 2 support and compatibility baggage

Examples:

- README and docs still advertise Python 2.7
- `test/test.sh` uses `python2`
- compatibility shims exist for Python 2-era behavior
- shell wrapper exists partly to find Python 2

Proposal:

- declare a modern support floor, preferably Python 3.10+ or at least 3.9+
- remove Python 2 classifiers from `setup.py`
- simplify code paths that only exist for old Python

This reduces maintenance cost dramatically and makes future Django work much more straightforward.

#### 15. Clean up docs and release workflow

Current issues:

- README links still use `http://` and `rawgit`, which is dead
- docs still describe the shell wrapper as central behavior
- install docs still recommend `sudo pip install`
- `build.sla` and `setup.py publish` depend on very old release patterns

Proposal:

- update docs for `pipx`, venvs, and editable installs
- document supported Python/Ansible versions explicitly
- replace `python setup.py sdist upload` and similar legacy release steps

## GitHub Backlog Triage

### PRs I would likely merge soon, with light review

- `#260` Replace `imp`
  - High value, directly fixes Python 3.12 breakage.
- `#214` Ini parse fixes
  - Strongly aligned with real parser bugs and issue `#232`.
- `#191` Use setuptools entry points instead of a custom script
  - Correct direction; may need rebasing and adaptation to current packaging choices.
- `#255` PEP 517/518 packaging cleanup
  - Good direction; probably needs refinement, but the modernization path is right.
- `#248` Header capitalization fix
  - Tiny, low-risk cleanup.

### PRs I would partially adopt or revisit, not merge blindly

- `#215` Parse inventory using Ansible Python API
  - Strategic value is high.
  - It is probably too large to merge untouched after sitting open for years.
  - I would mine it for design direction and test cases, then implement a cleaner version.
- `#240` Fix wrapper python lookup
  - Fine as a stopgap, but wrapper retirement is the stronger long-term fix.
- `#204` YAML inventory via `ansible-inventory`
  - Directionally useful, but if we adopt the Ansible API, I would prefer that route instead of shelling out.

### PRs I would defer or treat as optional feature work

- `#241`, `#167`, `#117`, `#168`, `#213`
  - Not wrong, but not the best use of effort until the compatibility and architecture baseline is healthy.

## Issue Triage Notes

### Issues that should be addressed as part of a modernization cycle

- `#259` Python 3.12 `imp` removal
- `#264` `--limit` delimiter parsing
- `#251` packaging 23.0 / invalid version
- `#261` missing modules / broken install assumptions in containers
- `#232` comments before `shlex.split`
- `#154` YAML inventory support
- `#224` constructed inventory support
- `#202` non-portable local asset references
- `#257` ESX facts rendering robustness
- `#250` markdown split behavior / output model confusion
- `#190` wrapper script broken in symlinked/venv installs

### Issues I would likely close with documentation, scope clarification, or later-roadmap notes

- `#236` CSV import for managing inventory
- `#237` CSV export button in fancy HTML
- `#220` column key match search
- `#206` only custom columns
- `#238` extra default columns in `txt_table`

Those may be valid requests, but they are feature work. They should not outrank platform health, parser correctness, or Django-readiness.

## Django-Readiness Recommendations

The current code should not be evolved directly into a Django UI by bolting Django onto the Mako/template model. That would preserve too much technical debt.

Instead, I recommend introducing a clear three-layer architecture:

1. **Collection layer**
   - reads fact trees, host_vars, group_vars, and inventories
   - resolves provenance
   - returns raw but structured inputs

2. **Normalization layer**
   - converts raw Ansible facts into a stable internal schema
   - computes canonical host fields
   - preserves unknown/raw payloads for future use

3. **Presentation layer**
   - current static HTML/CSV/Markdown/SQL outputs
   - future Django models, serializers, and views

### Suggested internal schema direction

At minimum, define Python objects or dataclasses for:

- `Host`
- `Group`
- `InventorySource`
- `FactSnapshot`
- `NormalizedNetworkInterface`
- `NormalizedStorageDevice`
- `RenderContext`

Important design choice:

- preserve both normalized fields and raw source payloads

That gives a future Django app a clean database path:

- normalized tables for queryable fields
- JSON fields for raw facts
- provenance records for where each value came from

### Data provenance should become first-class

Right now, updates are merged destructively into one dict. For Django, that will become painful.

Instead, future work should track:

- source type: setup facts, fact cache, host_vars, group_vars, custom facts, dynamic inventory
- source path
- merge precedence
- normalization warnings

That will make the eventual UI much better:

- explain where values came from
- show conflicts
- support re-imports safely

## Suggested Execution Order

### Phase 1: platform baseline

- merge/reimplement `#260`
- modernize tests so they run on Python 3.12+
- clean up packaging using `#191` and `#255` as references
- drop Python 2 support from docs and metadata

### Phase 2: correctness

- merge/reimplement `#214`
- fix `--limit` parsing
- sort filesystem traversal everywhere
- harden `deepupdate()`
- fix dynamic inventory children and/or add Ansible API parsing

### Phase 3: rendering stability

- normalize facts before template rendering
- fix split output directory behavior
- fix local asset copying
- add template regression tests for missing/partial facts

### Phase 4: architecture for the next-generation UI

- introduce internal normalized data objects
- separate collection from rendering
- version the JSON output schema
- start designing Django models around normalized host/group/fact/provenance tables

## Specific Code Areas Worth Refactoring Soon

- `src/ansible-cmdb.py`
  - CLI, config discovery, parameter parsing, and error handling are all coupled here.
- `src/ansiblecmdb/ansible.py`
  - this is the right place to split collection, merge, and inventory resolution responsibilities.
- `src/ansiblecmdb/parser.py`
  - a lot of legacy behavior is encoded here; correctness and test coverage need to improve together.
- `src/ansiblecmdb/util.py`
  - merge behavior should become explicit and typed.
- `src/ansiblecmdb/data/tpl/*`
  - templates should become thinner consumers of normalized data.
- `lib/`
  - the vendored dependency strategy should be revisited; it increases maintenance burden and complicates packaging.

## Final Recommendation

The best path is not "add a few fixes and then start Django". The best path is:

1. make ansible-cmdb healthy on modern Python
2. stabilize packaging and parser behavior
3. introduce a normalized internal host model
4. let both static templates and the future Django application consume that same model

If we do that, goal 1 and goal 2 reinforce each other instead of competing.
