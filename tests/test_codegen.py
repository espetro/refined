import subprocess
import sys
from pathlib import Path

import libcst as cst

from refined_py.codegen import transform


def _src(*lines: str) -> str:
    return "\n".join(lines) + "\n"


def test_simple_gt_predicate():
    source = _src(
        "from typing import Annotated",
        "from refined_py import Gt",
        "",
        "def f(x: Annotated[int, Gt(0)]) -> int:",
        "    return x",
    )
    result = transform(source)
    assert "if not isinstance(x, int) or not ((x > 0)):" in result
    assert 'raise TypeError(f"Validation failed for x={x}")' in result
    assert "from refined_py import Gt\n" not in result


def test_multiple_predicates():
    source = _src(
        "from typing import Annotated",
        "from refined_py import Ge, Le",
        "",
        "def f(x: Annotated[int, Ge(0), Le(100)]) -> int:",
        "    return x",
    )
    result = transform(source)
    assert "isinstance(x, int)" in result
    assert "x >= 0" in result
    assert "x <= 100" in result


def test_string_minlen():
    source = _src(
        "from typing import Annotated",
        "from refined_py import MinLen",
        "",
        "def f(name: Annotated[str, MinLen(1)]) -> str:",
        "    return name",
    )
    result = transform(source)
    assert "isinstance(name, str)" in result
    assert "len(name) >= 1" in result


def test_matches_predicate_adds_re_import():
    source = _src(
        "from typing import Annotated",
        "from refined_py import Matches",
        "",
        "def f(email: Annotated[str, Matches(r'^[^@]+@[^@]+$')]) -> str:",
        "    return email",
    )
    result = transform(source)
    assert "import re" in result
    assert "re.match(r'^[^@]+@[^@]+$', email) is not None" in result


def test_and_combinator():
    source = _src(
        "from typing import Annotated",
        "from refined_py import And, Gt, Lt",
        "",
        "def f(x: Annotated[int, And(Gt(0), Lt(100))]) -> int:",
        "    return x",
    )
    result = transform(source)
    assert "(x > 0) and (x < 100)" in result


def test_or_combinator():
    source = _src(
        "from typing import Annotated",
        "from refined_py import Lt, Or, Gt",
        "",
        "def f(x: Annotated[int, Or(Lt(0), Gt(100))]) -> int:",
        "    return x",
    )
    result = transform(source)
    assert "(x < 0) or (x > 100)" in result


def test_not_combinator():
    source = _src(
        "from typing import Annotated",
        "from refined_py import Gt, Not",
        "",
        "def f(x: Annotated[int, Not(Gt(0))]) -> int:",
        "    return x",
    )
    result = transform(source)
    assert "not (x > 0)" in result


def test_interval_predicate():
    source = _src(
        "from typing import Annotated",
        "from refined_py import Interval",
        "",
        "def f(x: Annotated[int, Interval(gt=0, lt=100)]) -> int:",
        "    return x",
    )
    result = transform(source)
    assert "x > 0" in result
    assert "x < 100" in result


def test_no_annotated_params_unchanged():
    source = _src(
        "def f(x: int) -> int:",
        "    return x",
    )
    result = transform(source)
    assert "isinstance" not in result


def test_multiple_functions():
    source = _src(
        "from typing import Annotated",
        "from refined_py import Gt",
        "",
        "def f(x: Annotated[int, Gt(0)]) -> int:",
        "    return x",
        "",
        "def g(s: Annotated[str, Gt(0)]) -> str:",
        "    return s",
    )
    result = transform(source)
    assert result.count("if not isinstance") == 2


def test_class_methods():
    source = _src(
        "from typing import Annotated",
        "from refined_py import Gt",
        "",
        "class C:",
        "    def method(self, x: Annotated[int, Gt(0)]) -> int:",
        "        return x",
    )
    result = transform(source)
    assert "if not isinstance(x, int) or not ((x > 0)):" in result


def test_single_line_function_converted():
    source = "def f(x: Annotated[int, Gt(0)]) -> int: return x\n"
    result = transform(source)
    assert "if not isinstance(x, int) or not ((x > 0)):" in result
    assert "return x" in result


def test_dry_run_flag(tmp_path: Path):
    src = tmp_path / "sample.py"
    original = (
        "from typing import Annotated\n"
        "from refined_py import Gt\n"
        "\n"
        "def f(x: Annotated[int, Gt(0)]) -> int:\n"
        "    return x\n"
    )
    src.write_text(original)

    output = subprocess.check_output(
        [sys.executable, "-m", "refined_py.codegen", str(src), "--dry-run"],
        text=True,
    )
    assert "if not isinstance(x, int) or not ((x > 0)):" in output
    assert src.read_text() == original  # unchanged


def test_inplace_mode(tmp_path: Path):
    src = tmp_path / "sample.py"
    original = (
        "from typing import Annotated\n"
        "from refined_py import Gt\n"
        "\n"
        "def f(x: Annotated[int, Gt(0)]) -> int:\n"
        "    return x\n"
    )
    src.write_text(original)

    subprocess.run(
        [sys.executable, "-m", "refined_py.codegen", str(src)],
        check=True,
    )
    result = src.read_text()
    assert "from refined_py import Gt" not in result
    assert "if not isinstance(x, int) or not ((x > 0)):" in result


def test_no_refined_py_imports_in_output():
    source = _src(
        "from typing import Annotated",
        "from refined_py import Gt, MinLen, Matches",
        "",
        "def f(x: Annotated[int, Gt(0)]) -> int:",
        "    return x",
    )
    result = transform(source)
    assert "refined_py" not in result


def test_valid_syntax_after_transform():
    source = _src(
        "from typing import Annotated",
        "from refined_py import Gt",
        "",
        "def f(x: Annotated[int, Gt(0)]) -> int:",
        "    return x",
    )
    result = transform(source)
    cst.parse_module(result)  # raises if invalid


def test_annotations_stripped_to_base_type():
    source = _src(
        "from typing import Annotated",
        "from refined_py import Gt",
        "",
        "def f(x: Annotated[int, Gt(0)]) -> int:",
        "    return x",
    )
    result = transform(source)
    assert "def f(x: int) -> int:" in result
    assert "x: Annotated" not in result
