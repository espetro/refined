"""refined-py: Near-zero-overhead refinement types for Python."""

from typing import Annotated, Any

from .core import (
    And,
    Ge,
    Gt,
    Interval,
    Le,
    Lt,
    Matches,
    MaxLen,
    MinLen,
    Not,
    Or,
)
from .enforce import refine, refine_dataclass


class Refined:
    """``Refined[T, Predicate]`` is an alias for ``Annotated[T, Predicate]``.

    Usage::

        PositiveInt = Refined[int, Gt(0)]
    """

    def __class_getitem__(cls, params: Any) -> Any:
        if not isinstance(params, tuple) or len(params) != 2:
            raise TypeError("Refined requires exactly 2 parameters: (type, predicate)")
        return Annotated[params[0], params[1]]


__all__ = [
    "And",
    "Ge",
    "Gt",
    "Interval",
    "Le",
    "Lt",
    "Matches",
    "MaxLen",
    "MinLen",
    "Not",
    "Or",
    "Refined",
    "refine",
    "refine_dataclass",
]
