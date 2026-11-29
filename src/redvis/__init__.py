"""redvis: plain text accounting, with country packs."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("redvis")
except PackageNotFoundError:  # running from a source tree without install
    __version__ = "0.0.0"
