"""Errors in the user's files, reported like a compiler does."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Note:
    """Another place that helps to explain an error."""

    path: Path
    line: int
    message: str

    def __str__(self) -> str:
        """Return the note in the form ``path:line: note: message``."""
        return f"{self.path}:{self.line}: note: {self.message}"


@dataclass(frozen=True)
class Error:
    """One error and where it is."""

    path: Path
    line: int | None
    message: str
    note: Note | None = None

    def __str__(self) -> str:
        """Return the error in the form ``path:line: error: message``.

        If there is a note, it follows on a line of its own.
        """
        place = f"{self.path}" if self.line is None else f"{self.path}:{self.line}"
        text = f"{place}: error: {self.message}"
        return text if self.note is None else f"{text}\n{self.note}"


class RedvisError(Exception):
    """Raised when a command cannot produce its output."""

    def __init__(self, errors: list[Error]) -> None:
        """Initialise with every error found.

        Args:
            errors: The errors, in the order they should be shown.
        """
        super().__init__("\n".join(map(str, errors)))
        self.errors = errors
