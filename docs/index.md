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

## Compatibility

The project name is `ansible-cmdb-ng`, but the current compatibility command
is still `ansible-cmdb`, and the Python package remains `ansiblecmdb`.
That lets existing local workflows continue to run while the fork evolves.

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
