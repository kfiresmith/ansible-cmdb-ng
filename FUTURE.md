# ansible-cmdb Roadmap

This document tracks the modernization roadmap for this checkout, with each
major item marked as completed or still in progress. The goal is to keep one
durable place that shows both what is already done and what still needs work.

## Roadmap Summary

| Phase | Item | Status |
| --- | --- | --- |
| `P0` | [Replace all `imp` usage](#replace-all-imp-usage) | Completed |
| `P0` | [Modernize packaging and installation](#modernize-packaging-and-installation) | Completed |
| `P0` | [Rebuild the test harness for supported Python](#rebuild-the-test-harness-for-supported-python) | Completed |
| `P1` | [Fix `--limit` parsing](#fix-limit-parsing) | Completed |
| `P1` | [Fix parser comments and `:vars` handling](#fix-parser-comments-and-vars-handling) | Completed |
| `P1` | [Stop nondeterministic traversal order](#stop-nondeterministic-traversal-order) | Completed |
| `P1` | [Fix deep merge semantics](#fix-deep-merge-semantics) | Completed |
| `P1` | [Improve dynamic inventory support](#improve-dynamic-inventory-support) | Completed |
| `P1` | [Make rendering robust to partial facts](#make-rendering-robust-to-partial-facts) | Completed |
| `P1` | [Fix split-output templates to honor `output_dir`](#fix-split-output-templates-to-honor-output-dir) | Completed |
| `P1` | [Fix `local_js=1` asset handling](#fix-local-js-asset-handling) | Completed |
| `P1` | [Reduce logic embedded in Mako templates](#reduce-logic-embedded-in-mako-templates) | Completed |
| `P2` | [Split CLI from library code cleanly](#split-cli-from-library-code-cleanly) | Completed |
| `P2` | [Remove Python 2 support and compatibility baggage](#remove-python-2-support-and-compatibility-baggage) | Completed |
| `P2` | [Clean up docs and release workflow](#clean-up-docs-and-release-workflow) | Completed |
| `P2` | [Align HTML templates with the project visual system](#align-html-templates-with-the-project-visual-system) | Completed |
| `P2` | [Prepare a public GitHub release scrub](#prepare-a-public-github-release-scrub) | Partially completed |
| `Phase A` | [Build a normalized export foundation](#phase-a-normalized-export-foundation) | Partially completed |
| `Phase B` | [Introduce a pluggable sink layer](#phase-b-pluggable-sink-layer) | Partially completed |
| `Phase C` | [Add a PostgreSQL writer](#phase-c-postgresql-writer) | Partially completed |
| `Phase D` | [Shape the schema for Django](#phase-d-schema-shaped-for-django) | Not started |
| `Phase E` | [Build the Django frontend](#phase-e-django-frontend) | Not started |

## Current Focus

- Phase A normalized export work now that packaging and HTML hardening are in a
  good state
- preparing the repo for a public GitHub mirror/release without carrying
  internal organization-specific references forward unnecessarily
- deciding how to phase the normalized export and direct PostgreSQL write work
- preparing for the eventual Django-facing data model without jumping into
  Phase D prematurely

## Current Verification Baseline

- `python3 --version` -> Python 3.12.3
- `python3 src/ansible-cmdb-ng.py --version` -> works
- `PYTHONPATH=src python3 -m ansiblecmdb_ng.cli --help` -> works
- `PYTHONPATH=src python3 -m unittest discover -s test -p '*.py'` -> 73 tests pass
- `python3 -m compileall src` -> passes
- `python3 -m pip wheel --no-deps --no-build-isolation . -w /tmp/ansible-cmdb-wheeltest` -> passes
- `./test/test.sh all` -> passes
- `./scripts/build-release.sh wheel` -> passes
- `./scripts/verify-install.sh all` -> passes

## Priority Plan

### P0: Restore basic viability on modern Python

Most of the original P0 blockers are already fixed. The remaining P0 work is
mostly cleanup of legacy packaging and compatibility residue.

#### Replace all `imp` usage

Status: Partially completed

Audit status:

- `src/ansiblecmdb_ng/render.py` now uses `importlib.machinery` and
  `importlib.util`
- `test/test.py` no longer imports `imp`
- `python3 src/ansible-cmdb-ng.py --version` now works on Python 3.12

Result:

- the original `imp` blocker is gone in this checkout
- issue `#259` and PR `#260` should no longer be treated as pending local work

Follow-up:

- add CI coverage for Python 3.12 and 3.13 when CI is introduced

#### Modernize packaging and installation

Status: Completed

Audit status:

- `pyproject.toml` exists and uses `setuptools.build_meta`
- `setup.py` now uses `setuptools`, package data, and `console_scripts`
- docs now describe editable installs, wheel builds, and clean install testing
- the installed CLI identity is now `ansible-cmdb-ng`
- `src/ansiblecmdb_ng/version.py` now exposes explicit source/build version
  helpers so packaging and release scripts do not accidentally read installed
  package metadata
- `setup.py` now uses those shared version helpers instead of duplicating the
  normalization logic
- `scripts/build-release.sh` now builds from the checkout version and writes a
  Debian launcher script instead of symlinking the repo-local wrapper
- direct-checkout docs now prefer `python3 -m ansiblecmdb_ng.cli`
- `./scripts/build-release.sh wheel` passes locally

Result:

- the remaining packaging work is now follow-up refinement rather than a Phase 1
  blocker
- `#191`, `#251`, `#255`, and `#261` should be treated as substantially
  addressed in this checkout's baseline workflow

#### Rebuild the test harness for supported Python

Status: Completed

Audit status:

- `test/test.py` no longer imports `imp`
- `test/test.py` no longer mutates `sys.path`
- `test/test.sh` now provides `all`, `unit`, `compileall`, and `install` modes
- `./test/test.sh` now runs the unit suite, `compileall`, and the editable plus
  wheel install smoke tests as one standard verification flow
- `PYTHONPATH=src python3 -m unittest discover -s test -p '*.py'` passes
- `./scripts/verify-install.sh` now exercises both editable and wheel installs
  in temporary virtual environments
- `.github/workflows/ci.yml` now runs unit tests and `compileall` across Python
  3.8 through 3.13, plus packaging smoke tests on Python 3.12
- regression coverage exists for:
  - `--limit` parsing
  - comment handling in `:vars`
  - dynamic inventory children
  - exclude-vars loading
  - split-template `output_dir`
  - deep-update incompatible list overwrite
- broader render regression coverage for sparse facts in `markdown`,
  `html_fancy`, `sql`, `csv`, and `txt_table`

Result:

- the supported-Python test workflow is restored and now has an explicit local
  and CI entry point

### P1: Fix correctness bugs in parsing and merging

#### Fix limit parsing

Status: Completed

Audit status:

- `src/ansiblecmdb_ng/ansible.py` now tokenizes `--limit` on both `,` and `:`
- `test/test.py` covers mixed include/exclude parsing

Result:

- the specific delimiter bug described in issue `#264` is fixed locally

Remaining caution:

- this is still a simple homegrown parser, not a full reimplementation of
  Ansible's host-pattern grammar

#### Fix parser comments and vars handling

Status: Completed

Audit status:

- `HostsParser._parse_line_entry()` now treats `:vars` lines separately
- `HostsParser.remove_comment_from_line()` preserves quoted strings while
  stripping comments
- `test/test.py` covers the `"don't"` comment case

Result:

- the `#232` parser bug should be treated as addressed in this checkout
- PR `#214` is best treated as already reflected here rather than pending local work

#### Stop nondeterministic traversal order

Status: Completed

Audit status:

- inventory directory scans use `sorted(os.listdir(...))`
- host vars and nested host-var files use sorted traversal
- group vars sort `dirnames` and filenames during `os.walk`
- fact-dir top-level file reads are sorted
- `test/test.py` now covers deterministic host/group var precedence across:
  - inline inventory vars
  - `group_vars/all`
  - `group_vars/<group>`
  - nested `group_vars` directories
  - multi-file `host_vars/<hostname>/`

Result:

- the main nondeterministic traversal hotspots called out in the original draft
  are already fixed locally
- the current precedence behavior is now locked in with regression coverage

#### Fix deep merge semantics

Status: Completed

Audit status:

- `ansiblecmdb_ng.util.MERGE_RULES` now documents the current merge contract in
  one place
- `deepupdate()` now follows that documented policy explicitly for:
  - dict recursion
  - list extension
  - set union
  - type-mismatch overwrite
  - `overwrite=False` fill-only behavior
- `deepupdate()` now overwrites incompatible scalar/dict targets when a later
  source provides a list
- `deepupdate()` now overwrites incompatible targets when a later source
  provides a set, instead of raising or mutating the wrong container type
- set-to-set updates still merge as unions
- merge decisions now come from explicit source-aware merge contexts for:
  - facts
  - inventory
  - ansible-inventory
  - structured inventory fallback
  - dynamic inventory
  - `host_vars/all`
  - host-specific `host_vars`
  - `group_vars/all`
  - group-specific `group_vars`
- `Ansible` now records a lightweight per-host merge trace that captures:
  - the source label
  - the merge context
  - the overwrite mode
  - the top-level keys merged for each step
  - the specific `hostvars` keys when host or group vars are applied
- `test/test.py` covers:
  - scalar-to-list overwrite
  - list-to-set overwrite
  - set-to-set merge
  - nested dict recursion
  - `overwrite=False` preserving existing scalars
  - `overwrite=False` still filling nested missing keys
  - source-aware merge policy resolution
  - ordered merge contexts for the precedence fixture host
  - ordered merge provenance for the precedence fixture host

Follow-up:

- provenance is captured as collector-side trace only; it is not yet normalized,
  persisted, or exposed in exported outputs
- keep that remaining provenance work on the future-work list as hardening, not
  as an unfixed crash

#### Improve dynamic inventory support

Status: Completed

Audit status:

- `.py` dynamic inventory scripts are now run under `sys.executable` instead of
  depending entirely on their shebang
- Python dynamic inventory scripts passed directly to `-i` no longer need the
  executable bit; they are now detected and run under `sys.executable`
- `DynInvParser` now resolves `children` groups
- `test/test.py` covers child-group propagation into parent group `atlanta`
- explicit YAML/JSON inventory files can now be loaded through
  `ansible-inventory --list` when `ansible-inventory` is installed
- direct `.json`, `.yml`, and `.yaml` inventory files that already follow the
  dynamic-inventory-style `all / children / hosts` structure can now fall back
  to the built-in structured-inventory parser when `ansible-inventory` is
  unavailable
- inventory directories that contain structured inventory sources can now be
  loaded through `ansible-inventory` as a single source, which avoids
  double-merging `host_vars` / `group_vars`
- direct inventory directories can now also fall back by parsing contained
  structured inventory files plus sibling `host_vars` / `group_vars` when
  `ansible-inventory` is unavailable
- `test/test.py` covers both explicit YAML inventory files and directory-based
  YAML inventory with host/group vars
- `test/test.py` now also covers direct YAML inventory file and directory
  fallback behavior when `ansible-inventory` is unavailable
- `test/test.py` now also covers a non-executable Python dynamic inventory
  script path
- `DynInvParser` now preserves top-level `all` group host discovery and vars
  without adding `all` to the rendered group list

Follow-up:

- Ansible Python API integration is still a valid future enhancement, but it is
  no longer required to make the current inventory feature set work on modern
  Python
- broader constructed-inventory compatibility is now primarily a future
  validation and integration concern rather than a Phase 1 correctness blocker
- treat `#224` and PR `#215` as future-work inputs rather than open baseline
  failures in this checkout

### P1: Harden rendering and template behavior

#### Make rendering robust to partial facts

Status: Completed

Audit status:

- the install-verification workflow exposed a remaining `html_fancy` crash path
  when memory or swap usage values were present as `None`
- presenter usage-bar helpers now normalize `None` used values to zero instead
  of raising during render
- the specific `net['network']` access called out in the original report now
  uses `net.get('network', '')`
- that should remove the concrete `KeyError: 'network'` path that was cited for
  issue `#257`
- `sql.tpl` now tolerates mount entries that omit `mount` or `size_available`
- `csv.tpl` and `txt_table.tpl` now use self-contained column extractors instead
  of relying on a leaked outer `host` variable
- `markdown.tpl` now uses shared presenter helpers for primary IP selection and
  IPv4 list rendering, which makes its Windows behavior consistent with the
  HTML outputs
- `sql.tpl` now uses the same shared presenter rules for host summary fields,
  which makes SQL output consistent with the other formats for Windows primary
  IP selection and OpenBSD version / vCPU handling
- `html_fancy_defs.html` now uses shared presenter helpers for memory, swap,
  and disk usage-bar calculations instead of doing percentage and GiB math
  inline in the template
- `html_fancy_defs.html` now also uses shared presenter helpers for remaining
  simple summary accessors such as groups, comments, external IDs, gathered
  timestamps, product identifiers, interface counts, IPv6 lists, and physical
  disk size labels
- `html_fancy_defs.html` now uses shared presenter helpers to build IPv4
  network rows and interface-detail payloads, so the template no longer walks
  raw interface facts inline for those views
- `html_fancy_defs.html` now uses shared presenter helpers for the `General`
  and `Hardware` detail-table rows, including the processor benchmark link
  metadata
- `html_fancy_defs.html` now uses shared presenter helpers for the top
  `Network` summary rows and the `Storage` detail-table rows as well, so those
  sections no longer do their own direct fact-shape branching in the template
- `html_fancy_defs.html` now also uses presenter helpers for `ansible_local`,
  `facter_*`, and controller-side `custom_facts` extraction before rendering
  the corresponding detailed fact blocks
- `html_fancy_defs.html` now also uses presenter-owned ordering for the
  `Groups` section and presenter-owned row payloads for the `Custom variables`
  section instead of sorting and branching over hostvars inline
- `html_fancy_defs.html` now also uses presenter-owned network section payloads
  for deciding when to show IPv4 overview data and for rendering interface
  detail rows, instead of branching on Windows and dict availability inline
- `test/test.py` now exercises sparse-fact rendering across:
  - `markdown`
  - `html_fancy`
  - `markdown_split`
  - `html_fancy_split`
  - `sql`
  - `csv`
  - `txt_table`
- `test/test.py` now also locks in that `None` memory and swap usage values do
  not crash presenter-driven usage bars

Follow-up:

- the larger normalization layer between collection and presentation is still a
  roadmap item, but it is no longer a blocker for the shipped sparse-facts
  rendering paths

#### Fix split-output templates to honor output dir

Status: Completed

Audit status:

- `ansiblecmdb_ng.util.get_output_dir()` centralizes the parameter handling
- `html_fancy_split.py` and `markdown_split.py` now honor `output_dir`
- `test/test.py` verifies `markdown_split` writes into the requested directory
- docs now describe `output_dir=<path>`

Result:

- issue `#250` should no longer be treated as untouched local work

#### Fix local JS asset handling

Status: Completed

Audit status:

- `html_fancy_split.py` now copies static assets into the output directory when
  `local_js=1`
- single-file `html_fancy` now inlines the required JS and image assets when
  `local_js=1`, so the generated HTML no longer depends on `file://` install
  paths
- `test/test.py` verifies that single-file local output does not contain
  `file://` references
- docs now describe both the single-file and split-output `local_js=1`
  behaviors

Result:

- issue `#202` should be treated as addressed locally

#### Reduce logic embedded in Mako templates

Status: Completed

Audit status:

- smaller template correctness fixes have landed:
  - `html_fancy_defs.html` now uses `isinstance(k, str)`
  - `html_fancy.tpl` now keeps the branded `Ansible-CMDB-ng` header stable
    instead of rewriting it while scrolling
- `ansiblecmdb_ng.presenter` now centralizes summary-report presentation
  helpers for:
  - default summary columns
  - column selection
  - row extraction
  - text-table width calculation
- the presenter layer now also centralizes shared host summary value logic for:
  - Windows-aware primary and all-IPv4 selection
  - OpenBSD-aware OS labels
  - shared FQDN, system, kernel, architecture, virtualization, vCPU, RAM, and
    root-disk display helpers
- the presenter layer now also centralizes usage-bar data preparation for:
  - memory usage
  - swap usage
  - per-mount disk usage
- the presenter layer now also centralizes simple fancy-summary values for:
  - sorted group display
  - dtap/customer/comment/external-ID fields
  - gathered timestamps and product identifiers
  - IPv6 lists, interface counts, and physical-disk labels
- the presenter layer now also centralizes network-detail data preparation for:
  - IPv4 network overview rows
  - interface detail blocks for both string-based and dict-based inventories
- the presenter layer now also centralizes detailed host table rows for:
  - the `General` section
  - the `Hardware` section
  - the `Operating System` section
  - the `Network` summary section
  - the `Storage` section
- the presenter layer now also centralizes supplemental fact payload extraction
  for:
  - `ansible_local`
  - `facter_*`
  - controller-side `custom_facts`
- the presenter layer now also centralizes:
  - sorted custom-variable detail rows for inventory-derived `hostvars`
  - sorted group lists reused by both summary and detailed fancy-HTML sections
- the presenter layer now also centralizes:
  - whether a host should expose an IPv4 overview table at all
  - interface-detail rows ready for direct detail-table rendering
- `csv.tpl` and `txt_table.tpl` now delegate their repeated summary-column
  extraction logic to that presenter layer
- `markdown.tpl`, `markdown_split_detail.tpl`, `html_fancy_defs.html`, and `sql.tpl` now reuse that
  presenter logic
  instead of carrying their own copies of the same host-summary rules
- `test/test.py` now covers presenter column selection and sparse-host value
  extraction directly, plus Windows/OpenBSD presenter edge cases, SQL
  summary-field behavior, fancy-HTML usage-bar rendering, deterministic
  fancy-summary helper values, structured network-detail helper output,
  detailed general/hardware/os/network/storage row generation, and both
  single-file plus split Markdown detail rendering through the presenter layer

Follow-up:

- a broader normalized render model is still future work for later phases, but
  the Mako-heavy P1 cleanup is no longer a blocking correctness item

### P2: CLI and code health cleanup

#### Split CLI from library code cleanly

Status: Completed

Audit status:

- CLI logic now lives in `src/ansiblecmdb_ng/cli.py`
- the console script entry point targets `ansiblecmdb_ng.cli:main`
- `src/ansible-cmdb-ng.py` is now just a thin wrapper
- `parse_user_params()` is a pure function over its argument

Result:

- the CLI split should not remain on the pending-work list

#### Remove Python 2 support and compatibility baggage

Status: Completed

Audit status:

- README and install docs now target Python 3 only
- `setup.py` advertises Python 3.8+ only
- `test/test.sh` now uses `python3`
- `parser.py` now imports standard `shlex` directly
- `ihateyaml.py` now imports `yaml3` directly
- the repo wrapper is now Python-3-only and fails clearly if `python3` is not
  available
- the dead vendored `_vendor/yaml/` tree and `_vendor/ushlex.py` are gone
- `python3 -m compileall src` now passes

Result:

- the Python-2 compatibility cleanup should no longer be treated as pending
  local work

#### Clean up docs and release workflow

Status: Completed

Audit status:

- docs now cover:
  - venv and editable installs
  - wheel and sdist builds
  - clean-environment install testing
  - the `verify-install.sh` packaging smoke-test helper
  - the `build-release.sh` helper
- `build-release.sh` now uses short readable revision suffixes like `r1`,
  `r2`, etc. for local artifacts instead of timestamp-heavy filenames, while
  still emitting Python- and Debian-compatible versions
- `build-release.sh` now also clears older wheel and `.deb` artifacts from
  `dist/` before each rebuild while advancing the tracked
  `.build-release-revision` counter so package revisions keep moving forward
  across developer checkouts
- explicit template names with extensions such as `-t html_fancy_split.py` and
  `-t html_fancy.tpl` now resolve correctly in installed-package runs instead of
  being looked up as `.py.py` / `.tpl.tpl`
- vendored Mako `invalid escape sequence` `SyntaxWarning` noise is now
  suppressed during normal CLI startup for both direct `mako.*` imports and the
  vendored `ansiblecmdb_ng._vendor.mako.*` import path on modern Python
- Mako imports are now also wrapped directly at the actual import sites in
  `render.py`, `cli.py`, and the split-template Python renderers so the warning
  suppression is applied where the compile-time import chatter occurs
- the major `sudo pip install` / `setup.py publish` style guidance is gone
- development docs now point to `./test/test.sh` as the standard local
  verification flow
- direct-checkout examples now use `python3 -m ansiblecmdb_ng.cli`

Result:

- the maintained docs and release path now point at the current packaging and
  verification workflow rather than the legacy helpers

#### Align HTML templates with the project visual system

Status: Completed

Goal:

- update the shipped HTML outputs to use the chosen colors, fonts, and related
  visual styling consistently

Audit status:

- the shared `html_fancy_defs.html` stylesheet now uses project brand CSS custom
  properties for the primary palette:
  - dark blue `#041E42`
  - bright blue `#00A9E0`
  - blue `#0069B1`
  - teal `#00B7BD`
  - cool gray `#53565A`
  - light neutrals `#BBBCBC` and `#E6E7E8`
- the shared HTML header, footer, links, overview table, controls, and detail
  sections now use that palette instead of the previous generic blues,
  teals, and grays
- the shared HTML templates now use the selected brand font stacks:
  - `Tide Sans` first when available
  - `Red Hat Display` as the approved substitute when remote fonts are allowed
  - `Arial` as the compatibility fallback
  - `Cormorant Garamond` as the approved serif accent face
- remote Google Fonts loading is only enabled for non-`local_js` HTML output,
  which preserves offline-friendly local output behavior while still improving
  branded typography for normal hosted viewing
- the shared HTML layout now has a stronger visual hierarchy pass:
  - card-style host detail surfaces
  - refined section dividers and table treatments
  - pill-style control affordances
  - responsive adjustments for narrower screens
- the shared HTML overview experience now also has stronger ergonomics and
  atmosphere:
  - a darker portal-inspired overview surface with light table text
  - striped overview rows for scanability
  - more polished search/filter pill styling and focus treatment
  - mobile-friendly search input sizing
  - branded header status text for rendered entry counts
- the host overview card no longer reuses DataTables' generated wrapper ID, and
  wide all-columns table views now stay contained within the styled surface via
  horizontal scrolling instead of visually spilling past the border treatment
- the host overview now keeps the leftmost hostname column visible while the
  rest of the table scrolls horizontally, which makes the all-columns view much
  easier to read
- the sticky hostname column now uses slightly larger, bolder typography so it
  reads more clearly as the key identifying field while scanning wide tables
- the overview table scroll handling now lives on the generated DataTables
  wrapper instead of the outer card shell, so wide split-output reports keep a
  visible horizontal scrollbar while still preserving the frozen hostname column
- the split overview now treats the search box, visible-entry tally, top
  horizontal scrollbar, and column headers as one sticky stack, which prevents
  overlap with table rows and keeps wide-table navigation usable while
  scrolling vertically
- the split overview now keeps the DataTables scroll-header block pinned under
  the sticky search toolbar and top scrollbar, and the visible-entry tally text
  now matches DataTables wording directly without extra prefix text
- the split overview now switches to an internal table-body scroll region on
  shorter viewports so the sticky control/header stack does not occlude the top
  visible rows while still staying pinned in place, without adding a large
  reserved gap on taller screens
- wide overview values such as long DNS CNAME lists now wrap within table cells
  instead of rendering as one enormous unbroken line, using a max-width cap on
  very long simple-text cells in the split overview table, with an explicit
  post-init layout settle so the initial page load matches the later
  sort/toggle behavior
- the HTML overview disk-usage bars now omit noisy `/snap/*` mounts and sort
  the remaining mounts alphabetically so the column is easier to scan
- the `PhysDisk size` overview column now also omits `loop*` devices, and the
  default visible overview columns now include both `Comment` and `Ext ID`
- the split HTML overview now also exposes a synced top horizontal scrollbar
  and a sticky header row, so wide tables remain navigable without scrolling to
  the bottom of long host lists first
- the `Shown columns` control deck now stays pinned beneath the report header
  while scrolling, which keeps wide-table column toggles available in the same
  visual space as the overview
- the overview title bar now stays branded as `Ansible-CMDB-ng`, while the
  section headings use normal title case instead of full uppercase styling
- the old patterned light framing around the overview has been replaced with a
  solid navy/steel-blue treatment closer to the Django portal reference palette,
  including the space between the fixed header and the overview card
- the overview table no longer depends on the old sort-arrow image assets for
  its sort and filter affordances; those cues now come from CSS-native glyphs
- `test/test.py` now checks for the brand palette variables, the selected font
  stack, the responsive branded CSS block, and the newer ergonomic CSS markers
  in rendered HTML output
- this work was guided by local visual-system reference material added during
  implementation:
  - `../ai-brandkit/brand/quick-rules.md`
  - `../ai-brandkit/brand/colors/palette.md`
  - `../ai-brandkit/brand/typography/typography.md`

Planned scope:

- apply the selected color palette to `html_fancy` and any related static assets
- update font usage to match the chosen type system
- preserve current behavior for split output, single-file output, and
  `local_js=1` portability while changing presentation
- prefer implementation against concrete local visual-system references rather
  than guessing colors or typography

Follow-up:

- the current pass remains intentionally non-logo and mostly CSS-first
- any further refinement here is optional polish, not blocked brand-adoption
  work

#### Prepare a public GitHub release scrub

Status: Partially completed

Goal:

- identify and remove or generalize local organization-specific references before
  mirroring the project publicly on GitHub

Audit status:

- a repo-wide scan of the tracked `ansible-cmdb` tree found live
  organization-specific references in:
  - `setup.py`
  - `src/ansiblecmdb_ng/version.py`
  - `contrib/debian/copyright`
  - `src/ansiblecmdb_ng/data/tpl/html_fancy_defs.html`
  - `test/test.py`
  - `FUTURE.md`
  - generated packaging metadata under `src/ansible_cmdb_ng.egg-info/`
- the internal GitLab URLs in `setup.py`, `version.py`, and Debian packaging
  metadata are now pointed at the public GitHub repository:
  `https://github.com/kfiresmith/ansible-cmdb-ng.git`
- the Debian copyright metadata no longer carries the stale predecessor-project
  author attribution line that did not accurately describe this maintained fork
- the generated `egg-info` metadata should not be hand-edited; it will refresh
  automatically after the source metadata points at the public repository
- the generated `src/ansible_cmdb_ng.egg-info/PKG-INFO` metadata has now been
  refreshed from source configuration and points at the public GitHub homepage
- the shipped HTML templates now use neutral `--brand-*` CSS custom property
  names while preserving the same palette and styling
- `test/test.py` now asserts those neutral `--brand-*` names directly
- the old pre-`src/` compatibility baggage is now reduced further:
  - the obsolete top-level `lib/` mirror is gone
  - the legacy `build.sla` automation file is gone
  - the old `contrib/release_Makefile` installer helper is gone
  - dead DataTables CSS sort-arrow image assets are gone
  - the stale generated `example/html_fancy.html` snapshot is gone
  - `example/generate.sh` now uses `PYTHONPATH=../src`
- `FUTURE.md` still contains some historical notes about local branding
  references and should continue to be normalized into generic visual-refresh
  language before a public mirror

GitHub-side release prep:

- create the GitHub repository and add it as a second remote
- push branches and tags to GitHub, then set the intended default branch
- configure any desired branch protection or PR requirements
- decide whether to use autogenerated release notes, optionally via
  `.github/release.yml`
- publish releases from tags and attach the built `.whl` and `.deb` artifacts

Recommended execution order:

- replace internal repository URLs in source metadata first
- rename the public-facing HTML/test variable names next
- scrub or rewrite the remaining organization-specific historical notes in
  `FUTURE.md`
- regenerate packaging metadata and verify builds after the metadata updates

## GitHub Backlog Triage

### PRs that are already reflected locally

- `#260` Replace `imp`
  - the local checkout already uses `importlib`
- `#214` Ini parse fixes
  - the parser behavior and tests are already aligned with this direction
- `#248` Header capitalization fix
  - the specific header mismatch no longer exists locally
- `#191` Use setuptools entry points instead of a custom script
  - this is already reflected in the current `console_scripts` entry point
- `#255` PEP 517/518 packaging cleanup
  - the local checkout already has `pyproject.toml` and a modernized packaging
    baseline, though not all cleanup is finished

### PRs I would still mine for follow-up work

- `#215` Parse inventory using Ansible Python API
  - still strategically valuable for future inventory work
- `#240` Fix wrapper python lookup
  - less important now, but still relevant if the repo wrapper remains
- `#204` YAML inventory via `ansible-inventory`
  - now partly reflected locally; still useful for follow-up comparison and
    broader edge-case coverage

### PRs I would still defer or treat as optional feature work

- `#241`, `#167`, `#117`, `#168`, `#213`
  - Not wrong, but not the best use of effort until the compatibility and architecture baseline is healthy.

## Issue Triage Notes

### Issues already resolved or substantially addressed locally

- `#259` Python 3.12 `imp` removal
- `#264` `--limit` delimiter parsing
- `#232` comments before `shlex.split`
- `#250` split-template output-dir handling
- `#230` exclude-vars implementation path
- `#202` non-portable local asset references
- `#251` packaging 23.0 / invalid version
- `#261` missing modules / broken install assumptions in containers
- `#154` YAML inventory support

### Issues that still belong on the modernization list

- `#224` constructed inventory support
- `#257` ESX facts rendering robustness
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

## Database And Django Roadmap

To support a future Django frontend, the project should grow a direct database
write path to PostgreSQL. That path should not be implemented by teaching the
existing `sql.tpl` template to talk to the network. Instead, database writes
should consume the same normalized internal dataset that static rendering uses.

### Why this should be phased

Direct PostgreSQL writes and a Django frontend touch several concerns at once:

- internal schema design
- import idempotency
- provenance tracking
- transaction/error handling
- operational configuration
- web UI expectations

Trying to do all of that in one pass would create a lot of churn. The safer
approach is to phase it.

### Recommended phases

#### Phase A: normalized export foundation

Goal:

- introduce a Python normalization layer that converts collected hosts into a
  stable internal dataset suitable for both SQL-style export and future ORM
  ingestion

Deliverables:

- Python dataclasses or equivalent normalized objects for host-level records
- one canonical place for computed fields such as `main_ip`, `os_version`,
  `vcpus`, memory, and root disk size
- SQL output refactored to consume that normalized dataset instead of doing all
  extraction logic in the template
- tests for normalization and output escaping

Status:

- partially completed

Audit status:

- `ansiblecmdb_ng.normalized` now introduces a first normalized dataclass layer
  with `HostSummaryRecord`, a richer `HostDataset` wrapper, and a top-level
  `NormalizedInventory` boundary
- host-summary normalization now lives in one Python place instead of being
  reconstructed ad hoc by the SQL template
- host datasets can now carry normalized related collections for:
  - groups
  - interfaces
  - per-interface IPv4/IPv6 addresses
  - mounts
- host datasets now also carry normalized ordered provenance records including:
  - source labels
  - merge contexts
  - overwrite modes
  - merged key lists
  - merged hostvar key lists when applicable
- `normalize_inventory(hosts)` now provides one explicit normalized dataset API
  that downstream sinks can consume instead of calling separate list helpers
- the top-level normalized inventory object now also carries summary metadata
  for host counts, provenance coverage, interface counts, and mount counts so
  downstream PostgreSQL/Django code can reason about the dataset without
  re-counting raw host structures
- the CLI render path now passes collector merge traces into template params so
  downstream sinks can opt into provenance-aware normalization without changing
  the raw host payload shape
- `sql.tpl` now consumes normalized host datasets rather than calling raw host
  presenter helpers inline for each field
- `test/test.py` now covers:
  - normalized host-summary values for Windows-style host data
  - normalized dataset values for groups, interfaces, addresses, and mounts
  - normalized provenance records carried in host datasets
  - the top-level normalized inventory boundary and ordering behavior
  - normalized inventory metadata summaries
  - deterministic ordering of normalized host summary output
  - deterministic ordering of normalized host dataset output
  - the existing SQL-render regression path on top of the normalized records

What is still incomplete:

- other renderers still consume raw host dicts and presenter helpers directly
- output escaping is still template-driven rather than centralized in the
  normalized layer

#### Phase B: pluggable sink layer

Goal:

- separate "collect and normalize data" from "write data somewhere"

Deliverables:

- sink abstraction for at least:
  - static template rendering
  - SQL file output
  - PostgreSQL network writes
- command-line options or library APIs that make the destination explicit
- a stable import contract for downstream tools

The important design point is that the sink should consume normalized dataset
objects rather than raw host dicts.

Status:

- partially completed

Audit status:

- `ansiblecmdb_ng.sink` now introduces a small sink-facing API via
  `SinkContext` and `build_sink_context(hosts, params)`
- `Render` now builds that sink context once per render call and injects both:
  - `sink`
  - `normalized_inventory`
  into Mako and Python template entrypoints
- `ansiblecmdb_ng.sinks.sql` now provides a first non-template sink module that
  renders SQL directly from `NormalizedInventory` / `SinkContext`
- the sink layer now also has a small structured result contract via
  `SinkResult` / `SinkWarning`, and the SQL sink exposes result-oriented helpers
  with host/statement metadata while keeping the existing text-returning APIs
  intact
- `ansiblecmdb_ng.sinks.base` now defines a reusable `BaseSink` contract with
  `write_inventory`, `write_context`, and `write_hosts`, and the SQL sink now
  implements that contract as `SQLSink`
- `sql_native.py` now exposes that Python SQL sink through the existing
  renderer infrastructure without changing the default `sql.tpl` path yet
- `sql.tpl` now consumes the injected `normalized_inventory` boundary instead of
  deciding for itself how to normalize incoming hosts
- `test/test.py` now covers:
  - direct sink-context construction
  - Mako renderer sink injection
  - Python renderer sink injection
  - direct SQL sink rendering from normalized inventory
  - structured SQL sink result rendering
  - SQL sink rendering through `SinkContext`
  - SQL sink class behavior through the new base sink contract
  - the `sql_native` Python renderer path

What is still incomplete:

- static renderers still mostly read raw `hosts` directly even though the sink
  context is now available
- there is still no live-write PostgreSQL sink implementation; the current
  PostgreSQL sink is dry-run planning only
- CLI sink selection and destination-specific APIs do not exist yet

#### Phase C: PostgreSQL writer

Goal:

- add a direct write mode that connects to PostgreSQL over the network and
  persists normalized data without going through emitted `.sql` files

Recommended shape:

- use a dedicated writer module, not template code
- use parameterized statements through a maintained PostgreSQL driver
- support transactions per import run
- support idempotent upserts
- store import metadata such as:
  - import timestamp
  - source paths
  - hostname count
  - warnings

Recommended operational requirements:

- DSN or explicit host/port/db/user/password configuration
- `sslmode` support
- dry-run mode
- verbose import summary
- failure reporting that identifies the host/object being written

Status:

- partially completed

Audit status:

- `ansiblecmdb_ng.sinks.postgres` now exists as a first destination-oriented
  PostgreSQL sink module with:
  - `PostgresConnectionParams`
  - `PostgresImportOptions`
  - `PostgresSink`
  - `write_postgres(...)`
- the PostgreSQL sink currently operates in dry-run planning mode and returns a
  structured `SinkResult` with:
  - host/group/interface/mount counts
  - import label and upsert mode
  - sanitized connection metadata
  - an explicit warning that live network writes are not implemented yet
- `test/test.py` now covers dry-run PostgreSQL sink planning, `write_hosts(...)`
  contract behavior, and the current rejection of non-dry-run/live-write mode

#### Phase D: schema shaped for Django

Goal:

- ensure the database layout can become the backing store for a Django app

Recommended model areas:

- `ImportRun`
- `SourceFile` or `InventorySource`
- `Host`
- `HostGroup`
- `HostGroupMembership`
- `HostSnapshot`
- `HostInterface`
- `HostAddress`
- `HostStorageDevice`
- `HostMount`
- `HostVariable`
- `NormalizationWarning`

Important design choices:

- keep queryable normalized columns for common UI/filter use cases
- preserve raw fact payloads in JSON/JSONB for completeness
- separate current host state from import-run snapshots when possible
- make provenance explicit rather than destructive-only merges

Status:

- not started

#### Phase E: Django frontend

Goal:

- build a web UI on top of PostgreSQL-backed normalized data

Recommended Django application areas:

- import administration
  - trigger imports
  - inspect import run history
  - view warnings and failures
- host inventory
  - searchable/sortable host list
  - filters for group, OS, environment, virtualization, warnings
- host detail
  - summary card
  - interfaces/IPs
  - storage/mounts
  - custom variables
  - raw facts tab
  - provenance tab
- group views
  - group membership
  - inherited variables
  - environment summaries
- change visibility
  - compare latest import to previous import
  - flag disappeared hosts
  - flag material fact changes

Recommended Django implementation notes:

- start with server-rendered Django views/admin, not SPA complexity
- use PostgreSQL JSONB for raw facts and provenance payloads
- expose a small internal API only after the data model is stable
- keep import/write logic outside views; prefer management commands and service
  modules

Status:

- not started

### Suggested PostgreSQL feature sequence

The direct database write feature itself should be implemented incrementally:

1. normalize host data in Python
2. refactor SQL template to consume normalized rows
3. add a PostgreSQL writer that writes a single `hosts` table
4. add import-run tracking and idempotent upsert behavior
5. expand into normalized related tables for interfaces, mounts, groups, and
   variables
6. build the Django UI on that schema

### Direct PostgreSQL write feature definition

The first direct-to-PostgreSQL feature should be intentionally narrow. It does
not need to solve the entire future CMDB on day one. It needs to establish a
safe, repeatable import path that Django can trust later.

Primary goals:

- connect to PostgreSQL over the network from `ansible-cmdb-ng`
- write normalized host data without generating an intermediate `.sql` file
- make repeated imports safe and idempotent
- preserve enough provenance that later Django screens can explain where a host
  record came from
- keep the write path independent from template rendering

Non-goals for the first iteration:

- no attempt to build a full Django app in the same change
- no attempt to mirror every Ansible fact into first-class relational columns
- no trigger-based or database-resident business logic beyond straightforward
  constraints/indexes
- no requirement to support multiple database engines; this should be
  PostgreSQL-specific

### Proposed operator interface

The CLI should make the destination explicit instead of overloading template
selection.

Possible shape:

```text
ansible-cmdb-ng \
  --sink postgres \
  --pg-dsn postgresql://cmdb_ingest@db.example.org/cmdb \
  --pg-schema ansible_cmdb \
  --import-label nightly-prod \
  --upsert-mode merge \
  --sslmode require \
  --inventory hosts \
  out/
```

Recommended flags/settings:

- `--sink postgres`
- `--pg-dsn`
- `--pg-host`
- `--pg-port`
- `--pg-dbname`
- `--pg-user`
- `--pg-password-env`
- `--pg-schema`
- `--sslmode`
- `--import-label`
- `--upsert-mode`
- `--dry-run`
- `--create-schema`
- `--fail-fast`

Notes:

- DSN should be the preferred configuration path
- password material should come from environment variables or `.pgpass`, not
  from cleartext command-line arguments where practical
- the writer should also be available as a Python API so a future Django
  management command can call the same service directly

### Proposed Python service boundary

The implementation should aim for a service boundary roughly like this:

```text
collect() -> normalized_dataset -> sink.write(dataset, options)
```

Suggested modules:

- `ansiblecmdb.collect`
- `ansiblecmdb.normalize`
- `ansiblecmdb.sinks.base`
- `ansiblecmdb.sinks.template`
- `ansiblecmdb.sinks.sql`
- `ansiblecmdb.sinks.postgres`

Suggested public write entry point:

```python
write_postgres(dataset, connection_params, import_options) -> ImportResult
```

That keeps the CLI small and gives future Django code a reusable import service
instead of shelling out to the command.

### Normalized dataset contract for database writes

Before any PostgreSQL work, the normalized dataset should become explicit. A
reasonable first contract would include:

- `ImportDataset`
  - import metadata
  - collected warnings
  - source descriptors
  - normalized hosts
- `NormalizedHost`
  - canonical hostname
  - inventory hostname
  - FQDN
  - status flags such as `is_active`, `is_reachable`, `has_warnings`
  - summary columns such as platform, distribution, version, architecture,
    virtualization type, CPU count, memory, main IP
  - raw merged facts payload
- `NormalizedGroupMembership`
- `NormalizedInterface`
- `NormalizedAddress`
- `NormalizedMount`
- `NormalizedStorageDevice`
- `NormalizedVariable`
- `NormalizationWarning`

Every record written to PostgreSQL should be traceable back to:

- import run
- source type
- source path or logical source name
- normalized object identity

That provenance is the bridge between the existing file-based workflow and the
future Django UI.

### First-pass PostgreSQL schema

The first schema does not need to be perfect, but it should be shaped so Django
models can map onto it cleanly later.

Recommended initial tables:

#### `import_run`

Purpose:

- one row per invocation of the PostgreSQL writer

Suggested columns:

- `id`
- `started_at`
- `finished_at`
- `status`
- `import_label`
- `tool_version`
- `hostname_count`
- `warning_count`
- `source_summary_jsonb`
- `options_jsonb`
- `error_summary`

#### `host`

Purpose:

- stable host identity and latest-known summary fields

Suggested columns:

- `id`
- `canonical_name`
- `inventory_name`
- `fqdn`
- `display_name`
- `main_ip`
- `primary_group`
- `platform`
- `distribution`
- `distribution_version`
- `architecture`
- `virtualization_type`
- `vcpus`
- `memory_mb`
- `root_disk_bytes`
- `first_seen_run_id`
- `last_seen_run_id`
- `is_active`
- `has_warnings`
- `raw_facts_jsonb`
- `normalized_summary_jsonb`

Recommended uniqueness/index direction:

- unique on `canonical_name`
- index on `main_ip`
- index on `distribution`
- index on `primary_group`
- GIN index on selected JSONB columns only if query patterns justify it

#### `host_snapshot`

Purpose:

- immutable per-import record of what was seen during one run

Suggested columns:

- `id`
- `import_run_id`
- `host_id`
- `snapshot_hash`
- `canonical_name`
- `main_ip`
- `status`
- `raw_facts_jsonb`
- `normalized_summary_jsonb`

This table matters because Django will eventually want change history, not just
latest state.

#### `host_group_membership`

Suggested columns:

- `id`
- `import_run_id`
- `host_id`
- `group_name`
- `source_jsonb`

#### `host_interface`

Suggested columns:

- `id`
- `import_run_id`
- `host_id`
- `name`
- `mac_address`
- `mtu`
- `state`
- `kind`
- `is_default`
- `payload_jsonb`

#### `host_address`

Suggested columns:

- `id`
- `import_run_id`
- `host_interface_id`
- `address`
- `family`
- `prefix_length`
- `netmask`
- `network`
- `scope`
- `is_primary`

#### `host_mount`

Suggested columns:

- `id`
- `import_run_id`
- `host_id`
- `mount_path`
- `device`
- `fstype`
- `size_bytes`
- `payload_jsonb`

#### `normalization_warning`

Suggested columns:

- `id`
- `import_run_id`
- `host_id`
- `code`
- `severity`
- `message`
- `source_jsonb`

### Recommended write semantics

The writer should behave more like an ingest pipeline than a report generator.

Recommended semantics:

- each invocation creates an `import_run` row first
- all writes for a run happen inside a transaction by default
- `host` is upserted by stable canonical host identity
- related rows tied to a run, such as interfaces and mounts, should usually be
  written as replace-for-this-run snapshots rather than field-by-field merges
- `host_snapshot` should remain append-only
- if a host disappears from a later run, mark `host.is_active = false` only if
  the operator explicitly chooses semantics that allow absence detection

Recommended upsert modes:

- `merge`
  - update latest-known host summary fields and append a new snapshot
- `snapshot-only`
  - append run and snapshot records but do not mutate current-state rows
- `replace-scope`
  - treat the incoming source set as authoritative for a specific inventory
    scope and mark previously seen-but-now-absent hosts inactive

The default should be `merge`, because it is the least surprising and the
lowest-risk operationally.

### Failure handling and observability

Direct network writes need better operator feedback than template rendering.

Recommended behavior:

- collect host-level validation errors before opening the write transaction when
  possible
- report the host and object type that failed on database exceptions
- surface counts for inserted, updated, unchanged, warning, and failed records
- leave the final `import_run` row in a clear terminal status:
  - `succeeded`
  - `failed`
  - `partial` only if partial-commit mode is ever introduced

For the first version, I would avoid partial commits. All-or-nothing imports are
far easier to reason about.

### Driver and PostgreSQL feature choices

Recommended technical choices:

- use `psycopg` version 3 rather than reviving old DB-API patterns
- use parameterized statements everywhere
- keep schema management in explicit SQL migration files rather than building
  tables implicitly in application code, except perhaps for a guarded
  `--create-schema` bootstrap option
- use PostgreSQL `jsonb` for raw facts, provenance payloads, and source
  summaries
- consider `COPY` only later; it is not necessary for the first feature unless
  imports are already proven to be very large

### Django-readiness implications

If the schema above is followed, the later Django project can start with fairly
direct models:

- `ImportRun`
- `Host`
- `HostSnapshot`
- `HostGroupMembership`
- `HostInterface`
- `HostAddress`
- `HostMount`
- `NormalizationWarning`

That enables a pragmatic first Django frontend:

- admin/history around `ImportRun`
- filtered host list from `Host`
- detail pages composed from the latest `Host` row plus related records from the
  most recent `HostSnapshot` import run
- comparison views based on `HostSnapshot`

The key point is that Django should read from a schema designed for application
queries, not from whatever happened to be easiest for a template to print.

### Concrete implementation slices

To reduce risk, I would break the work into code-sized slices:

1. add normalized host dataclasses and tests
2. make the existing SQL template read normalized objects
3. introduce sink selection in the CLI without changing default behavior
4. add a `postgres` sink that writes only `import_run` and `host`
5. add `host_snapshot` and run summaries
6. add related table writers for groups, interfaces, addresses, and mounts
7. add import provenance and warning persistence
8. add Django models or a separate Django prototype against that schema

That sequence keeps each change reviewable and preserves a working static-report
tool at every stage.

## Suggested Execution Order

### Phase 1: platform baseline [Completed]

- packaging and release scripts now share explicit source/build version helpers
- `./test/test.sh` is now the standard local verification flow
- CI coverage now exists for Python 3.8 through 3.13 plus packaging smoke tests

### Phase 2: correctness

- harden `deepupdate()`
- continue dynamic inventory work with either Ansible API integration or a more
  capable parser path
- decide whether YAML / constructed inventory support is in scope

### Phase 3: rendering stability

- normalize facts before template rendering
- add template regression tests for missing/partial facts
- reduce data extraction and normalization logic inside Mako templates

### Phase 4: architecture for the next-generation UI

- introduce internal normalized data objects
- separate collection from rendering
- version the JSON output schema
- start designing Django models around normalized host/group/fact/provenance tables

## Specific Code Areas Worth Refactoring Soon

- `src/ansiblecmdb_ng/ansible.py`
  - this is the right place to split collection, merge, and inventory resolution responsibilities.
- `src/ansiblecmdb_ng/parser.py`
  - a lot of legacy behavior is encoded here; correctness and test coverage need to improve together.
- `src/ansiblecmdb_ng/util.py`
  - merge behavior should become explicit and typed.
- `src/ansiblecmdb_ng/data/tpl/*`
  - templates should become thinner consumers of normalized data.
- `src/ansiblecmdb_ng/_vendor/`
  - the vendored dependency strategy should be revisited; it increases maintenance burden and complicates packaging.
- `src/ansiblecmdb_ng/cli.py`
  - the split has happened, but packaging/config-discovery cleanup can continue here.

## Final Recommendation

The best path is not "add a few fixes and then start Django". The best path is:

1. finish the remaining packaging and Python-2-baggage cleanup
2. stabilize parser, merge, and rendering behavior
3. introduce a normalized internal host model
4. let both static templates and the future Django application consume that same model

If we do that, goal 1 and goal 2 reinforce each other instead of competing.
