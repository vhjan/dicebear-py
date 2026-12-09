"""Errors raised by dicebear. Every one is a :class:`DiceBearError`."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

__all__ = [
    "DiceBearError",
    "ErrorDetail",
    "ValidationError",
    "OptionsValidationError",
    "StyleValidationError",
    "UnknownStyleError",
    "CircularColorReferenceError",
    "RasterUnavailableError",
]


class DiceBearError(Exception):
    """Base class of every error this package raises."""


@dataclass(frozen=True)
class ErrorDetail:
    """One problem found during validation.

    ``path`` is a JSON pointer into the validated value (``""`` for the value
    itself), e.g. ``/backgroundColor/0`` or ``/components/eyes/variants``.
    """

    path: str
    message: str

    def __str__(self) -> str:
        return f"{self.path}: {self.message}" if self.path else self.message


class ValidationError(DiceBearError, ValueError):
    """Input failed validation. :attr:`errors` lists every problem that was found."""

    def __init__(self, prefix: str, errors: Iterable[ErrorDetail]) -> None:
        self.errors: tuple[ErrorDetail, ...] = tuple(errors)
        super().__init__(f"{prefix}: " + "; ".join(str(error) for error in self.errors))


class OptionsValidationError(ValidationError):
    """Avatar options are invalid for the schema or for the chosen style."""

    def __init__(self, errors: Iterable[ErrorDetail]) -> None:
        super().__init__("Invalid options", errors)


class StyleValidationError(ValidationError):
    """A style definition is invalid."""

    def __init__(self, errors: Iterable[ErrorDetail]) -> None:
        super().__init__("Invalid style definition", errors)


class UnknownStyleError(DiceBearError, LookupError):
    """No style with the requested name exists."""

    def __init__(self, name: str, suggestions: Sequence[str] = ()) -> None:
        self.name = name
        self.suggestions = tuple(suggestions)
        hint = f" Did you mean {' or '.join(repr(s) for s in self.suggestions)}?" if self.suggestions else ""
        super().__init__(f"Unknown style {name!r}.{hint}")


class CircularColorReferenceError(DiceBearError, ValueError):
    """Colors of a style definition reference each other in a loop."""

    def __init__(self, chain: Sequence[str]) -> None:
        self.chain = tuple(chain)
        super().__init__("Circular color reference: " + " → ".join(self.chain))


class RasterUnavailableError(DiceBearError, ImportError):
    """PNG, JPEG and WebP output need the optional raster dependencies."""

    def __init__(self) -> None:
        super().__init__('PNG, JPEG and WebP output need the "all" extra: pip install "dicebear[all]"')
