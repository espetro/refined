"""Milestone 2 — @refine_dataclass demo."""

from dataclasses import dataclass
from typing import Annotated

from refined_py import Ge, MaxLen, MinLen, refine_dataclass


@refine_dataclass
@dataclass
class User:
    name: Annotated[str, MinLen(1)]
    age: Annotated[int, Ge(0)]
    email: Annotated[str, MaxLen(254)]


if __name__ == "__main__":
    alice = User("Alice", 30, "alice@example.com")
    print(f"OK: {alice}")

    try:
        User("", 30, "x@y.com")  # empty name
    except Exception as exc:
        print(f"Caught empty name: {exc.__class__.__name__}")

    try:
        User("Bob", -1, "bob@example.com")  # negative age
    except Exception as exc:
        print(f"Caught negative age: {exc.__class__.__name__}")
