# ansible-cmdb-ng

`ansible-cmdb-ng` is a hard fork of the original `ansible-cmdb` project.
This repository is the continuation of that codebase for teams that want a
cleaner, actively maintained, Python-3-only path forward.

The immediate focus is:

- keeping the static CMDB generator healthy on modern Python
- fixing long-standing parser, packaging, and template issues
- preparing the codebase for a future database-backed Django UI

## Project stance

This fork is a clean break in project direction, maintenance, and release
philosophy. Documentation in this repository is written for
`ansible-cmdb-ng`, not for the original upstream project.

For compatibility, the current codebase still exposes the historical
`ansible-cmdb` console command and Python package layout. That lets existing
automation keep working while the fork continues to modernize internally.

## What It Does

`ansible-cmdb-ng` reads Ansible fact output and turns it into browsable,
searchable reports. It can also merge in information from inventory files,
`host_vars`, `group_vars`, dynamic inventory, and user-defined extensions.

Built-in output formats currently include:

- `html_fancy`
- `html_fancy_split`
- `markdown`
- `markdown_split`
- `json`
- `csv`
- `sql`
- `txt_table`

## Quick Start

The recommended workflow today is to run from a local checkout or editable
install while the fork continues to evolve.

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install -e .
```

Gather facts:

```bash
mkdir out
ansible -m setup --tree out/ all
```

Generate a report:

```bash
ansible-cmdb out/ > overview.html
```

You can also run directly from the repository without installing:

```bash
PYTHONPATH=lib:src python3 src/ansible-cmdb.py out/ > overview.html
```

## Local Documentation

- [Overview](docs/index.md)
- [Installation and local packaging](docs/installation.md)
- [Usage](docs/usage.md)
- [Development](docs/dev.md)
- [FAQ](docs/faq.md)

## Current Priorities

- modern Python compatibility and packaging hygiene
- parser correctness for real-world inventories
- template robustness for incomplete or uneven fact sets
- separating collection, normalization, and presentation for the next-gen UI

## License

This project remains licensed under the GPLv3. See [LICENSE](LICENSE).
