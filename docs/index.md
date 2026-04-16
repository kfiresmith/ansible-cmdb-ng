## About

`ansible-cmdb-ng` is a hard fork of the original `ansible-cmdb` project.
This fork keeps the static-report workflow intact while modernizing the code
for current Python, current packaging practices, and future architectural
changes.

Today the project still generates static outputs from Ansible fact gathering,
but the codebase is also being prepared for a later database-backed Django UI.

## Current Scope

The fork currently focuses on:

- modern Python compatibility
- packaging and CLI reliability
- inventory and parser correctness
- template robustness
- cleaner separation between data collection and presentation

## Install Identity

The fork now has its own install surface:

- Python distribution: `ansible-cmdb-ng`
- Console command: `ansible-cmdb-ng`
- Python module: `ansiblecmdb_ng`

## Lineage

The fork is intentionally separate in packaging and direction, but it is also
open about its roots. The original `ansible-cmdb` project provided the core
idea, early implementation, and much of the practical behavior this project
still benefits from.

In particular, `ansible-cmdb-ng` gives positive credit to Ferry Boender as the
primary author of the original project, as well as to the upstream community
that helped turn it into a useful tool for operations teams.

## Output Formats

Built-in output formats / templates include:

- Fancy HTML: `html_fancy`
- Split HTML: `html_fancy_split`
- JSON: `json`
- CSV: `csv`
- Markdown: `markdown`
- Split Markdown: `markdown_split`
- SQL: `sql`
- Plain text table: `txt_table`

## Getting Started

See:

- [Installation](installation.md)
- [Usage](usage.md)
- [Development](dev.md)
- [FAQ](faq.md)
