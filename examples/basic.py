"""Milestone 1 smoke test: @refine decorator with Annotated predicates."""

from typing import Annotated

from refined_py import Gt, refine

PositiveInt = Annotated[int, Gt(0)]


@refine
def double(x: PositiveInt) -> int:
    return x * 2


# Should pass
print(f"double(5) = {double(5)}")

# Should raise
try:
    double(-1)
    print("ERROR: double(-1) should have raised!")
except Exception as e:
    print(f"double(-1) correctly raised: {type(e).__name__}")
