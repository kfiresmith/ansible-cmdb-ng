## Requirements

`ansible-cmdb-ng` currently targets **Python 3.8+**.

The project is exercised primarily on Linux with current Python 3 releases,
but the code is normal Python packaging and should work anywhere Ansible fact
output and Python are available.

## Naming Note

The fork is named `ansible-cmdb-ng`, but the current compatibility command is
still:

    ansible-cmdb

Likewise, the Python package layout in this repository still uses the historic
`ansiblecmdb` module name while the forked project stabilizes.

## Local Development Environment

Create an isolated environment from the repository root:

    python3 -m venv .venv
    . .venv/bin/activate
    python3 -m pip install --upgrade pip

## Editable Install

For day-to-day development, install the checkout in editable mode:

    python3 -m pip install -e .

That gives you the `ansible-cmdb` command while keeping imports pointed at
your working tree.

Verify the install:

    ansible-cmdb --help
    ansible-cmdb --version

## Run Directly From The Checkout

If you do not want to install the package, you can run the CLI directly from
the repository:

    PYTHONPATH=lib:src python3 src/ansible-cmdb.py --help

This is also the simplest way to smoke-test local changes without touching a
virtual environment.

## Build Packages Locally

### Build a wheel with pip

The most direct supported packaging path from the checkout is:

    python3 -m pip wheel --no-deps --no-build-isolation . -w dist/

This writes a wheel into `dist/`.

### Build wheel and source distribution with build

If you want both a wheel and source tarball:

    python3 -m pip install build
    python3 -m build

This produces artifacts in `dist/`, typically including:

- `ansible_cmdb-<version>-py3-none-any.whl`
- `ansible_cmdb-<version>.tar.gz`

## Install a Built Artifact

To test the built wheel in a fresh environment:

    python3 -m venv /tmp/ansible-cmdb-ng-test
    . /tmp/ansible-cmdb-ng-test/bin/activate
    python3 -m pip install dist/ansible_cmdb-*.whl
    ansible-cmdb --version

## Basic Local Run

Generate some Ansible fact output:

    mkdir out
    ansible -m setup --tree out/ all

Then render a report:

    ansible-cmdb out/ > overview.html

Or, from the checkout without installing:

    PYTHONPATH=lib:src python3 src/ansible-cmdb.py out/ > overview.html

## Useful Local Verification Commands

Run the test suite:

    PYTHONPATH=lib:src python3 -m unittest discover -s test -p '*.py'

Render against example data:

    PYTHONPATH=lib:src python3 src/ansible-cmdb.py example/out > /tmp/cmdb.html
    PYTHONPATH=lib:src python3 src/ansible-cmdb.py -i example/hosts example/out > /tmp/cmdb.html
    PYTHONPATH=lib:src python3 src/ansible-cmdb.py -t html_fancy_split -p output_dir=/tmp/cmdb,local_js=1 -i example/hosts example/out

## Legacy Helpers

The repository still contains some legacy helper scripts and historical build
artifacts from the original codebase. They are not the recommended path for
local development or packaging. Prefer the editable install, direct checkout
execution, and wheel/sdist build flows above.
