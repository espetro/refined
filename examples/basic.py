"""Milestone 1 smoke test: @refine decorator with Annotated predicates."""

from typing import Annotated

from refined_py import Gt, refine

PositiveInt = Annotated[int, Gt(0)]


@refine
def double(x: PositiveInt) -> int:
    return x * 2


if __debug__:
    print(f"double(5) = {double(5)}")
    try:
        double(-1)
        print("ERROR: double(-1) should have raised!")
    except Exception as e:
        print(f"double(-1) correctly raised: {type(e).__name__}")
else:
    print("Running with -O: @refine is no-op")
    print(f"double(5) = {double(5)}")
    print(f"double(-1) = {double(-1)}")
