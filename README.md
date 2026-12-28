# redvis

[![PyPI version](https://badge.fury.io/py/redvis.svg)](https://pypi.org/project/redvis/)
[![Tests](https://github.com/redvis-org/redvis/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/redvis-org/redvis/actions/workflows/test.yml)
[![Documentation status](https://app.readthedocs.org/projects/redvis/badge/?version=latest)](https://redvis.readthedocs.io/)

Plain text accounting, with country packs.

redvis aims to be a general-purpose plain text accounting tool, with
country-specific functionality delivered as *country packs*. The first
country pack, Sweden, ships as part of the main package.

> **Status:** early pre-alpha. The only working commands so far make
> an income statement and a balance sheet, and the file format is a draft.

## Installation

redvis is [on PyPI](https://pypi.org/project/redvis/):

```
pip install redvis
```

## Documentation

The documentation is at <https://redvis.readthedocs.io/>.

## Development

With [uv](https://docs.astral.sh/uv/):

```
uv run ruff check
uv run ty check
uv run pylint src tests
uv run pytest
```

## License

AGPL-3.0-or-later. See [LICENSE](LICENSE).
