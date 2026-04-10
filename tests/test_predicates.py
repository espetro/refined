"""Tests for Layer 1 predicate vocabulary."""

import annotated_types as at

from refined_py.core import (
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


def test_gt_is_frozen():
    p = Gt(5)
    assert p.gt == 5


def test_lt_is_frozen():
    p = Lt(10)
    assert p.lt == 10


def test_ge_is_frozen():
    p = Ge(0)
    assert p.ge == 0


def test_le_is_frozen():
    p = Le(100)
    assert p.le == 100


def test_interval_stores_bounds():
    p = Interval(gt=0, lt=10)
    assert p.gt == 0
    assert p.lt == 10
    assert p.ge is None
    assert p.le is None


def test_minlen_is_frozen():
    p = MinLen(3)
    assert p.min_length == 3


def test_maxlen_is_frozen():
    p = MaxLen(10)
    assert p.max_length == 10


def test_matches_stores_regex():
    p = Matches("[a-z]+")
    assert p.regex == "[a-z]+"


def test_and_stores_preds():
    p = And(Gt(0), Lt(10))
    assert len(p.preds) == 2
    assert isinstance(p.preds[0], Gt)
    assert isinstance(p.preds[1], Lt)


def test_or_stores_preds():
    p = Or(Gt(100), Lt(0))
    assert len(p.preds) == 2


def test_not_stores_pred():
    p = Not(Gt(0))
    assert isinstance(p.pred, Gt)


def test_gt_compatible_with_annotated_types():
    assert isinstance(Gt(0), at.Gt)


def test_lt_compatible_with_annotated_types():
    assert isinstance(Lt(0), at.Lt)


def test_ge_compatible_with_annotated_types():
    assert isinstance(Ge(0), at.Ge)


def test_le_compatible_with_annotated_types():
    assert isinstance(Le(0), at.Le)


def test_minlen_compatible_with_annotated_types():
    assert isinstance(MinLen(1), at.MinLen)


def test_maxlen_compatible_with_annotated_types():
    assert isinstance(MaxLen(10), at.MaxLen)
