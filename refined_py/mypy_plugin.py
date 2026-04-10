"""Layer 4 — Mypy plugin for Refined types."""

from __future__ import annotations

from collections.abc import Callable

from mypy.plugin import Plugin
from mypy.typeanal import AnalyzeTypeContext
from mypy.types import AnyType, Type, TypeOfAny


def analyze_refined_type(ctx: AnalyzeTypeContext) -> Type:
    """Expand ``Refined[T, Predicate]`` to just ``T`` for mypy analysis."""
    args = getattr(ctx.type, "args", [])
    if len(args) != 2:
        return AnyType(TypeOfAny.from_error)

    return ctx.api.analyze_type(args[0])


class RefinedPlugin(Plugin):
    def get_type_analyze_hook(self, fullname: str) -> Callable[[AnalyzeTypeContext], Type] | None:
        if fullname == "refined_py.Refined":
            return analyze_refined_type
        return None


def plugin(version: str) -> type[Plugin]:
    return RefinedPlugin
