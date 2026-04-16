## Requirements

Ansible-cmdb requires **Python 3.8+**.

In theory, it should work on any system that can run Python, including BSD,
Linux, Windows, Solaris and MacOS. In practice, ansible-cmdb is developed on
Linux and regularly exercised on current Python 3 releases.

## Installation

Ansible-cmdb is distributed as a normal Python package. The recommended
installation methods are `pipx` for a user-facing command-line install or
`pip` inside a virtual environment.

### With pipx

For an isolated command-line install:

    pipx install ansible-cmdb

To upgrade later:

    pipx upgrade ansible-cmdb

### With pip

Inside a virtual environment:

    python3 -m venv .venv
    . .venv/bin/activate
    python3 -m pip install --upgrade pip
    python3 -m pip install ansible-cmdb

To upgrade later:

    python3 -m pip install --upgrade ansible-cmdb

### From a Git checkout

If you are working from source and want an editable install:

    git clone https://github.com/fboender/ansible-cmdb.git
    cd ansible-cmdb
    python3 -m venv .venv
    . .venv/bin/activate
    python3 -m pip install --upgrade pip
    python3 -m pip install -e .

You can also run directly from the repository without installing:

    PYTHONPATH=lib:src python3 src/ansible-cmdb.py --help

### Building a wheel

To build a wheel from the current checkout:

    python3 -m pip wheel --no-deps --no-build-isolation . -w dist/

This project also still includes `build.sla` helper targets for local
development, but the supported packaging path is the standard Python build
system defined in `pyproject.toml`.
