# ansible-cmdb-ng

`ansible-cmdb-ng` is a hard fork of the original `ansible-cmdb` project.
This repository is the continuation of that codebase for teams that want a
cleaner, actively maintained, Python-3-only path forward.

The immediate focus is:

- keeping the static CMDB generator healthy on modern Python
- fixing long-standing parser, packaging, and template issues
- preparing the codebase for a future database-backed Django UI

## Project stance

This fork is a clean break in project direction, maintenance, release
philosophy, and install surface. Documentation in this repository is written
for `ansible-cmdb-ng`, not for the original upstream project.

The install identity is now:

- Python distribution: `ansible-cmdb-ng`
- Console command: `ansible-cmdb-ng`
- Python module: `ansiblecmdb_ng`

## Lineage

`ansible-cmdb-ng` exists because the original `ansible-cmdb` created a very
useful and durable foundation for turning Ansible facts into practical CMDB
reports.

This fork explicitly gives credit to Ferry Boender, the primary author and
maintainer of the original project, and to the upstream contributors who made
`ansible-cmdb` broadly useful in real environments. `ansible-cmdb-ng` is meant
to build on that work respectfully while taking the codebase in a new
direction.

## What It Does

`ansible-cmdb-ng` reads Ansible fact output and turns it into browsable,
searchable reports. It can also merge in information from inventory files,
`host_vars`, `group_vars`, dynamic inventory, and user-defined extensions.
When `ansible-inventory` is available, explicit YAML/JSON inventory sources are
also supported through its `--list` output path.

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
ansible-cmdb-ng out/ > overview.html
```

You can also run directly from the repository without installing:

```bash
PYTHONPATH=src python3 -m ansiblecmdb_ng.cli out/ > overview.html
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
