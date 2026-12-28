"""Errors and warnings about the user's files, reported like a compiler does."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar


@dataclass(frozen=True)
class Note:
    """Another place that helps to explain an error or a warning."""

    path: Path
    line: int
    message: str

    def __str__(self) -> str:
        """Return the note in the form ``path:line: note: message``."""
        return f"{self.path}:{self.line}: note: {self.message}"


@dataclass(frozen=True)
class Diagnostic:
    """An error or a warning, and where it is."""

    kind: ClassVar[str]

    path: Path
    line: int | None
    message: str
    note: Note | None = None

    def __str__(self) -> str:
        """Return the diagnostic in the form ``path:line: kind: message``.

        If there is a note, it follows on a line of its own.
        """
        place = f"{self.path}" if self.line is None else f"{self.path}:{self.line}"
        text = f"{place}: {self.kind}: {self.message}"
        return text if self.note is None else f"{text}\n{self.note}"


class Error(Diagnostic):
    """Something wrong, which stops the command from producing its output."""

    kind = "error"


class FileWarning(Diagnostic):
    """Something that may be wrong, but does not stop the command."""

    kind = "warning"


class RedvisError(Exception):
    """Raised when a command cannot produce its output."""

    def __init__(self, diagnostics: Sequence[Diagnostic]) -> None:
        """Initialise with everything found.

        Args:
            diagnostics: The errors and any warnings, in the order to show them.
        """
        super().__init__("\n".join(map(str, diagnostics)))
        self.diagnostics = diagnostics
