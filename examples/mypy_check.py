from typing import Annotated

from refined_py import Gt, Refined


def take_positive(x: Refined[int, Gt(0)]) -> int:
    return x


# Valid usage — mypy should accept
take_positive(5)
y: int = take_positive(5)

# Raw Annotated[T, Predicate] is also understood as subtype of T
raw: Annotated[int, Gt(0)] = 5
w: int = raw

# --- Intentional type errors for demonstration ---
take_positive("hello")  # error: str is not int
bad: str = take_positive(5)  # error: int is not str
