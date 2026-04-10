from typing import Annotated


def process_score(score: Annotated[int, Gt(0), Le(100)]) -> int:
    if not isinstance(score, int) or not ((score > 0) and (score <= 100)):
        raise TypeError(f"Validation failed for score={score}")
    return score * 2


def greet(name: Annotated[str, MinLen(1), MaxLen(50)]) -> str:
    if not isinstance(name, str) or not ((len(name) >= 1) and (len(name) <= 50)):
        raise TypeError(f"Validation failed for name={name}")
    return f"Hello, {name}"


if __name__ == "__main__":
    print(process_score(50))
    print(greet("World"))
