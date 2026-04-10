"""Layer 1 — Predicate vocabulary for refinement types.

All predicates are frozen dataclasses. Where predicates overlap with
``annotated-types``, we subclass for compatibility
(e.g. ``isinstance(Gt(0), annotated_types.Gt)`` is True).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import annotated_types as at


@dataclass(frozen=True, slots=True)
class Gt(at.Gt):
    """Value must be greater than *n*."""

    pass


@dataclass(frozen=True, slots=True)
class Lt(at.Lt):
    """Value must be less than *n*."""

    pass


@dataclass(frozen=True, slots=True)
class Ge(at.Ge):
    """Value must be greater than or equal to *n*."""

    pass


@dataclass(frozen=True, slots=True)
class Le(at.Le):
    """Value must be less than or equal to *n*."""

    pass


@dataclass(frozen=True, slots=True)
class Interval:
    """Value must satisfy the given bounds (any combination of gt/ge/lt/le)."""

    gt: Any | None = None
    ge: Any | None = None
    lt: Any | None = None
    le: Any | None = None


@dataclass(frozen=True, slots=True)
class MinLen(at.MinLen):
    """Sequence length must be >= *n*."""

    pass


@dataclass(frozen=True, slots=True)
class MaxLen(at.MaxLen):
    """Sequence length must be <= *n*."""

    pass


@dataclass(frozen=True, slots=True)
class Matches:
    """String must match *regex*."""

    regex: str


@dataclass(frozen=True, slots=True)
class And:
    """All predicates must hold (conjunction)."""

    preds: tuple[Any, ...]

    def __init__(self, *preds: Any) -> None:
        object.__setattr__(self, "preds", preds)


@dataclass(frozen=True, slots=True)
class Or:
    """Any predicate must hold (disjunction)."""

    preds: tuple[Any, ...]

    def __init__(self, *preds: Any) -> None:
        object.__setattr__(self, "preds", preds)


@dataclass(frozen=True, slots=True)
class Not:
    """Predicate must not hold (negation)."""

    pred: Any
