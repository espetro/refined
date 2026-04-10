"""Tests for Layer 2 @refine and @refine_dataclass enforcement."""

import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated

import pytest

from refined_py import (
    And,
    Ge,
    Gt,
    Le,
    Lt,
    Matches,
    MaxLen,
    MinLen,
    Or,
    refine,
    refine_dataclass,
)

PROJECT_ROOT = Path("/Users/joaquin.terrasamoya/Documents/prjcts/_own/refined")


PositiveInt = Annotated[int, Gt(0)]
BoundedInt = Annotated[int, Ge(0), Le(100)]
ShortStr = Annotated[str, MaxLen(3)]
EmailLike = Annotated[str, Matches(r"^[^@]+@[^@]+$")]


def test_refine_passes_valid():
    @refine
    def double(x: PositiveInt) -> int:
        return x * 2

    assert double(5) == 10


def test_refine_rejects_invalid():
    @refine
    def double(x: PositiveInt) -> int:
        return x * 2

    with pytest.raises(Exception):
        double(-1)


def test_refine_multiple_predicates():
    @refine
    def clamp(x: BoundedInt) -> int:
        return x

    assert clamp(50) == 50

    with pytest.raises(Exception):
        clamp(-1)

    with pytest.raises(Exception):
        clamp(101)


def test_refine_string_predicate():
    @refine
    def greet(name: ShortStr) -> str:
        return f"hi {name}"

    assert greet("hi") == "hi hi"

    with pytest.raises(Exception):
        greet("hello")


def test_refine_matches_predicate():
    @refine
    def send(email: EmailLike) -> str:
        return f"sending to {email}"

    assert send("a@b") == "sending to a@b"

    with pytest.raises(Exception):
        send("not-an-email")


def test_refine_and_combinator():
    T = Annotated[int, And(Gt(0), Lt(100))]

    @refine
    def f(x: T) -> int:
        return x

    assert f(50) == 50

    with pytest.raises(Exception):
        f(0)

    with pytest.raises(Exception):
        f(100)


def test_refine_or_combinator():
    T = Annotated[int, Or(Gt(100), Lt(0))]

    @refine
    def f(x: T) -> int:
        return x

    assert f(200) == 200
    assert f(-5) == -5

    with pytest.raises(Exception):
        f(50)


def test_refine_plain_hint_passes_through():
    @refine
    def add(x: int, y: int) -> int:
        return x + y

    assert add(3, 4) == 7


def test_refine_noop_with_optimize():
    code = (
        "import sys\n"
        f"sys.path.insert(0, {str(PROJECT_ROOT)!r})\n"
        "from refined_py import refine, Gt\n"
        "from typing import Annotated\n"
        "\n"
        "PositiveInt = Annotated[int, Gt(0)]\n"
        "\n"
        "@refine\n"
        "def double(x):\n"
        "    return x * 2\n"
        "\n"
        "double(-1)\n"
        "print('NO_OP_OK')\n"
    )
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
        f.write(code)
        f.flush()
        result = subprocess.run(
            [sys.executable, "-O", f.name],
            capture_output=True,
            text=True,
        )
    assert result.returncode == 0, f"stderr: {result.stderr}"
    assert "NO_OP_OK" in result.stdout


def test_refine_dataclass_valid():
    @refine_dataclass
    @dataclass
    class User:
        name: Annotated[str, MinLen(1)]
        age: Annotated[int, Ge(0)]

    u = User("Alice", 30)
    assert u.name == "Alice"
    assert u.age == 30


def test_refine_dataclass_invalid_name():
    @refine_dataclass
    @dataclass
    class User:
        name: Annotated[str, MinLen(1)]
        age: Annotated[int, Ge(0)]

    with pytest.raises(Exception):
        User("", 30)


def test_refine_dataclass_invalid_age():
    @refine_dataclass
    @dataclass
    class User:
        name: Annotated[str, MinLen(1)]
        age: Annotated[int, Ge(0)]

    with pytest.raises(Exception):
        User("Bob", -1)


def test_refine_dataclass_noop_with_optimize():
    code = (
        "import sys\n"
        f"sys.path.insert(0, {str(PROJECT_ROOT)!r})\n"
        "from refined_py import refine_dataclass, MinLen\n"
        "from typing import Annotated\n"
        "from dataclasses import dataclass\n"
        "\n"
        "@refine_dataclass\n"
        "@dataclass\n"
        "class User:\n"
        "    name: Annotated[str, MinLen(1)]\n"
        "\n"
        "User('')\n"
        "print('NO_OP_OK')\n"
    )
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
        f.write(code)
        f.flush()
        result = subprocess.run(
            [sys.executable, "-O", f.name],
            capture_output=True,
            text=True,
        )
    assert result.returncode == 0, f"stderr: {result.stderr}"
    assert "NO_OP_OK" in result.stdout
