"""Sphinx configuration for the redvis documentation."""

from redvis import __version__

project = "redvis"
author = "Alain Mosnier"
project_copyright = "2026, Alain Mosnier"
release = __version__
version = __version__

extensions = ["myst_parser", "sphinx_argparse_cli"]
myst_enable_extensions = ["colon_fence", "deflist"]
exclude_patterns = ["_build"]

html_theme = "furo"
html_title = f"redvis {release}"
