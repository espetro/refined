from typing import Annotated

from refined_py import Gt, Le, MaxLen, MinLen


def process_score(score: Annotated[int, Gt(0), Le(100)]) -> int:
    return score * 2


def greet(name: Annotated[str, MinLen(1), MaxLen(50)]) -> str:
    return f"Hello, {name}"


if __name__ == "__main__":
    print(process_score(50))
    print(greet("World"))
