"""Sphinx configuration for the redvis documentation."""

import sys
from pathlib import Path

from redvis import __version__

sys.path.insert(0, str(Path(__file__).parent / "_ext"))

project = "redvis"
author = "Alain Mosnier"
project_copyright = "2026, Alain Mosnier"
release = __version__
version = __version__

extensions = ["myst_parser", "sphinx_argparse_cli", "table_schema"]
myst_enable_extensions = ["colon_fence", "deflist"]
exclude_patterns = ["_build"]

html_theme = "furo"
html_title = f"redvis {release}"
