"""Layer 2 — Dev-mode enforcement via beartype.

Provides ``@refine`` (function decorator) and ``@refine_dataclass``
(class decorator) that validate ``Annotated[T, predicate]`` hints at
the call boundary.

When ``python -O`` is used (``__debug__ is False``), both decorators
are complete no-ops — zero runtime cost.
"""

from __future__ import annotations

import re
import typing
from typing import Annotated, Any, get_args, get_origin, get_type_hints

from .core import And, Ge, Gt, Interval, Le, Lt, Matches, MaxLen, MinLen, Not, Or

if typing.TYPE_CHECKING or __debug__:
    from beartype.vale import Is  # type: ignore[import-untyped]


def _make_gt(n: Any) -> Any:
    def check(x: Any) -> bool:
        return x > n

    return check


def _make_lt(n: Any) -> Any:
    def check(x: Any) -> bool:
        return x < n

    return check


def _make_ge(n: Any) -> Any:
    def check(x: Any) -> bool:
        return x >= n

    return check


def _make_le(n: Any) -> Any:
    def check(x: Any) -> bool:
        return x <= n

    return check


def _make_interval(gt: Any, ge: Any, lt: Any, le: Any) -> Any:
    def check(x: Any) -> bool:
        if gt is not None and not (x > gt):
            return False
        if ge is not None and not (x >= ge):
            return False
        if lt is not None and not (x < lt):
            return False
        if le is not None and not (x <= le):
            return False
        return True

    return check


def _make_min_len(n: int) -> Any:
    def check(x: Any) -> bool:
        return len(x) >= n

    return check


def _make_max_len(n: int) -> Any:
    def check(x: Any) -> bool:
        return len(x) <= n

    return check


def _make_matches(pattern: str) -> Any:
    compiled = re.compile(pattern)

    def check(x: Any) -> bool:
        return compiled.match(x) is not None

    return check


def _pred_to_vale(pred: Any) -> Any:
    if isinstance(pred, Gt):
        return Is[_make_gt(pred.gt)]
    if isinstance(pred, Lt):
        return Is[_make_lt(pred.lt)]
    if isinstance(pred, Ge):
        return Is[_make_ge(pred.ge)]
    if isinstance(pred, Le):
        return Is[_make_le(pred.le)]
    if isinstance(pred, Interval):
        return Is[_make_interval(pred.gt, pred.ge, pred.lt, pred.le)]
    if isinstance(pred, MinLen):
        return Is[_make_min_len(pred.min_length)]
    if isinstance(pred, MaxLen):
        return Is[_make_max_len(pred.max_length)]
    if isinstance(pred, Matches):
        return Is[_make_matches(pred.regex)]
    if isinstance(pred, And):
        result = _pred_to_vale(pred.preds[0])
        for p in pred.preds[1:]:
            result = result & _pred_to_vale(p)
        return result
    if isinstance(pred, Or):
        result = _pred_to_vale(pred.preds[0])
        for p in pred.preds[1:]:
            result = result | _pred_to_vale(p)
        return result
    if isinstance(pred, Not):
        return ~_pred_to_vale(pred.pred)
    raise TypeError(f"Unknown predicate type: {type(pred).__name__}")


def _translate_hints(hints: dict[str, Any]) -> dict[str, Any]:
    translated: dict[str, Any] = {}
    for name, hint in hints.items():
        if get_origin(hint) is not Annotated:
            translated[name] = hint
            continue
        args = get_args(hint)
        base_type = args[0]
        validators = [_pred_to_vale(meta) for meta in args[1:]]
        if len(validators) == 1:
            translated[name] = Annotated[base_type, validators[0]]
        else:
            combined = validators[0]
            for v in validators[1:]:
                combined = combined & v
            translated[name] = Annotated[base_type, combined]
    return translated


def refine(fn: Any) -> Any:
    """Decorate a function to validate ``Annotated[T, predicate]`` parameters.

    When ``__debug__`` is ``False`` (``python -O``), returns *fn* unchanged.
    """
    if not __debug__:
        return fn

    from beartype import beartype  # type: ignore[import-untyped]

    hints = get_type_hints(fn, include_extras=True)
    translated = _translate_hints(hints)
    fn.__annotations__ = translated
    return beartype(fn)


def refine_dataclass(cls: Any) -> Any:
    """Decorate a dataclass to validate ``Annotated[T, predicate]`` on ``__init__``.

    Apply **after** ``@dataclass``::

        @refine_dataclass
        @dataclass
        class User:
            name: Annotated[str, MinLen(1)]

    When ``__debug__`` is ``False`` (``python -O``), returns *cls* unchanged.
    """
    if not __debug__:
        return cls

    from beartype import beartype  # type: ignore[import-untyped]

    init = cls.__init__
    hints = get_type_hints(init, include_extras=True)
    translated = _translate_hints(hints)
    init.__annotations__ = translated
    cls.__init__ = beartype(init)  # type: ignore[assignment]
    return cls
