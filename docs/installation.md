## Requirements

`ansible-cmdb-ng` currently targets **Python 3.8+**.

The project is exercised primarily on Linux with current Python 3 releases,
but the code is normal Python packaging and should work anywhere Ansible fact
output and Python are available.

## Does It Require Ansible To Run?

`ansible-cmdb-ng` does **not** import or depend on the Ansible Python package
at runtime. The application logic lives inside this package and operates on:

- fact files produced by `ansible -m setup --tree ...`
- fact-cache directories passed with `--fact-cache`
- static inventory files and directories
- `host_vars` / `group_vars`
- dynamic inventory script output

That means an isolated virtual environment is a perfectly reasonable way to run
the tool.

The only times you still need Ansible itself are outside the package runtime:

- when you want to gather fresh facts with `ansible -m setup`
- when your workflow depends on an external dynamic inventory script that has
  its own Ansible or environment assumptions

If you already have fact output on disk, `ansible-cmdb-ng` can render reports
without Ansible being installed inside the same venv.

## Install Identity

The fork now installs with its own distinct names:

    ansible-cmdb-ng      # console command
    ansiblecmdb_ng       # Python module
    ansible-cmdb-ng      # distribution name

## Local Development Environment

Create an isolated environment from the repository root:

    python3 -m venv .venv
    . .venv/bin/activate
    python3 -m pip install --upgrade pip

At this point everything installed with `pip` stays isolated inside `.venv/`.
That isolation does not interfere with normal report generation.

On Ubuntu or Debian, make sure the machine has Python venv support installed
before starting. In practice that usually means the distro's Python 3 venv and
pip packages are present. If you plan to build wheels or sdists locally,
install the distro equivalents of `build`, `setuptools`, and `wheel` as well,
or let `pip` download them into the venv.

## Editable Install

For day-to-day development, install the checkout in editable mode:

    python3 -m pip install -e .

That gives you the `ansible-cmdb-ng` command while keeping imports pointed at
your working tree.

Verify the install:

    ansible-cmdb-ng --help
    ansible-cmdb-ng --version

An editable install is the easiest option when you are actively changing code
in the repository.

## Run Directly From The Checkout

If you do not want to install the package, you can run the CLI directly from
the repository:

    PYTHONPATH=src python3 -m ansiblecmdb_ng.cli --help

This is also the simplest way to smoke-test local changes without touching a
virtual environment.

## Build Packages Locally

If you want to test the exact artifact that would be installed elsewhere,
build a wheel first and then install that wheel into a clean virtual
environment.

### Build a wheel with pip

The most direct supported packaging path from the checkout is:

    python3 -m pip wheel --no-deps --no-build-isolation . -w dist/

This writes a wheel into `dist/`.

Step by step:

    rm -rf dist/
    python3 -m pip wheel --no-deps --no-build-isolation . -w dist/
    ls dist/

### Build wheel and source distribution with build

If you want both a wheel and source tarball:

    python3 -m pip install build
    python3 -m build

This produces artifacts in `dist/`, typically including:

- `ansible_cmdb_ng-<version>-py3-none-any.whl`
- `ansible_cmdb_ng-<version>.tar.gz`

## Install a Built Artifact

To test the built wheel in a fresh environment:

    python3 -m venv /tmp/ansible-cmdb-ng-test
    . /tmp/ansible-cmdb-ng-test/bin/activate
    python3 -m pip install dist/ansible_cmdb_ng-*.whl
    ansible-cmdb-ng --version

That workflow is the closest match to how a future `.deb` package will be
validated: build an artifact, install it into a clean environment, and verify
the command entry point.

For a repeatable scripted version of that check, run:

    ./scripts/verify-install.sh wheel

## Recommended Local Packaging Workflow

If you specifically want a repeatable "package first, then install" flow, use:

1. Create a build environment:

       python3 -m venv .venv-build
       . .venv-build/bin/activate
       python3 -m pip install --upgrade pip build

2. Build artifacts:

       python3 -m build

3. Create a separate clean test environment:

       deactivate
       python3 -m venv /tmp/ansible-cmdb-ng-test
       . /tmp/ansible-cmdb-ng-test/bin/activate

4. Install the wheel:

       python3 -m pip install /path/to/repo/dist/ansible_cmdb_ng-*.whl

5. Verify the install:

       ansible-cmdb-ng --version
       ansible-cmdb-ng --help

6. Render a sample report:

       ansible-cmdb-ng /path/to/facts > overview.html

If you want to avoid cross-contamination while testing packaging changes, keep
your build venv and your install-test venv separate.

## Repeatable Install Verification

The repository includes a helper that automates the two most useful packaging
smoke tests:

- editable install verification
- built wheel verification

Run both:

    ./scripts/verify-install.sh

Run only the editable-install path:

    ./scripts/verify-install.sh editable

Run only the wheel-install path:

    ./scripts/verify-install.sh wheel

The script creates temporary virtual environments, verifies the installed
`ansible-cmdb-ng` command, and renders example reports from `example/out`.

## Building Release Artifacts

The repository now includes a release helper that builds the two main
distributable artifacts:

- a Python wheel
- a Debian/Ubuntu `.deb`

Run both:

    ./scripts/build-release.sh

Build only the wheel:

    ./scripts/build-release.sh wheel

Build only the `.deb`:

    ./scripts/build-release.sh deb

Artifacts are written to:

    dist/

Typical outputs look like:

- `ansible_cmdb_ng-<version>-py3-none-any.whl`
- `ansible-cmdb-ng_<deb-version>_all.deb`

The release helper now uses short readable revision suffixes for local build
artifacts instead of timestamps, for example:

- `ansible_cmdb_ng-0.dev0+r1-py3-none-any.whl`
- `ansible-cmdb-ng_0~dev0+r1_all.deb`

Each run removes older wheel and `.deb` artifacts for the selected build mode
before writing the new ones, so `dist/` stays uncluttered. The repo-tracked
`.build-release-revision` file now acts as the shared baseline seed, while the
ignored local `.build-release-revision.local` file records the newest build
made from your checkout. That keeps revisions moving forward across rebuilds
without dirtying the repo every time. You can override it explicitly with
`ANSIBLE_CMDB_NG_BUILD_REVISION`, for example:

    ANSIBLE_CMDB_NG_BUILD_REVISION=7 ./scripts/build-release.sh

The Debian package is currently built as a pure-Python `Architecture: all`
package and is aimed at modern Ubuntu and Debian releases where `python3` is
available.

## Offline Or Restricted-Network Builds

If you are building in a restricted environment, pay attention to Python build
backend availability.

`ansible-cmdb-ng` uses `setuptools` as its build backend via `pyproject.toml`.
That means these commands may try to fetch packaging tools if they are missing
from the venv:

- `python3 -m pip install -e .`
- `python3 -m build`
- `python3 -m pip wheel .`

If network access is limited, pre-install or otherwise provide:

- `setuptools`
- `wheel`
- `build` when using `python3 -m build`

In those environments, the most predictable flow is often:

1. Prepare a build venv with packaging tools already installed.
2. Build a wheel from the source tree.
3. Install the resulting wheel into a separate clean venv.

That same pattern will also map well to future Debian and Ubuntu package
builds.

## What Actually Needs To Be Present At Runtime

For normal report generation, the runtime needs:

- Python
- this package and its Python dependencies
- input data such as fact files, fact-cache files, or inventory sources

It does **not** need:

- the Ansible Python package
- an Ansible checkout
- a system-wide Ansible install, unless you are gathering new facts as part of
  the same workflow

One practical caveat: if you rely on a dynamic inventory script, that script is
executed by `ansible-cmdb-ng` and may have its own external dependency
requirements. Python-based scripts passed directly to `-i` do not need the
executable bit, because `ansible-cmdb-ng` will run them with the current Python
interpreter.

Likewise, if you want YAML/JSON inventory support through
`ansible-inventory --list`, the `ansible-inventory` command needs to be
available in the environment where you run `ansible-cmdb-ng`. For simpler
structured inventories that already follow the dynamic-inventory-style `all /
children / hosts` shape, `ansible-cmdb-ng` also has a built-in YAML/JSON
fallback path.

## Basic Local Run

Generate some Ansible fact output:

    mkdir out
    ansible -m setup --tree out/ all

Then render a report:

    ansible-cmdb-ng out/ > overview.html

Or, from the checkout without installing:

    PYTHONPATH=src python3 -m ansiblecmdb_ng.cli out/ > overview.html

## Useful Local Verification Commands

Run the standard local verification flow:

    ./test/test.sh

That script runs the unit suite, `compileall`, and the editable plus wheel
install smoke tests.

If you only want the unit suite:

    PYTHONPATH=src python3 -m unittest discover -s test -p '*.py'

Render against example data:

    PYTHONPATH=src python3 -m ansiblecmdb_ng.cli example/out > /tmp/cmdb.html
    PYTHONPATH=src python3 -m ansiblecmdb_ng.cli -i example/hosts example/out > /tmp/cmdb.html
    PYTHONPATH=src python3 -m ansiblecmdb_ng.cli -t html_fancy_split -p output_dir=/tmp/cmdb,local_js=1 -i example/hosts example/out

## Legacy Helpers

The repository still contains some legacy helper scripts and historical build
artifacts from the original codebase. They are not the recommended path for
local development or packaging. Prefer the editable install, direct checkout
execution, and wheel/sdist build flows above.
