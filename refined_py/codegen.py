"""Layer 3 — Code generation CLI for inline validation guards."""

from __future__ import annotations

import difflib
import sys
from pathlib import Path

import libcst as cst


class _RefineTransformer(cst.CSTTransformer):
    """Inject flat isinstance + predicate guards for Annotated parameters."""

    def __init__(self) -> None:
        self._needs_re_import = False

    def _is_annotated(self, annotation: cst.Annotation | None) -> cst.Subscript | None:
        if annotation is None:
            return None
        ann = annotation.annotation
        if isinstance(ann, cst.Subscript) and isinstance(ann.value, cst.Name):
            if ann.value.value == "Annotated":
                return ann
        return None

    def _build_predicate_expr(self, node: cst.BaseExpression, param_name: str) -> str | None:
        if isinstance(node, cst.Call):
            if not isinstance(node.func, cst.Name):
                return None
            pred_name = node.func.value
            return self._call_predicate_expr(pred_name, node, param_name)

        if isinstance(node, cst.Tuple):
            parts = []
            for elem in node.elements:
                expr = self._build_predicate_expr(elem.value, param_name)
                if expr is None:
                    return None
                parts.append(expr)
            return " and ".join(f"({p})" for p in parts)

        return None

    def _call_predicate_expr(self, pred_name: str, node: cst.Call, param_name: str) -> str | None:
        if pred_name == "Gt":
            return f"{param_name} > {_arg_value(node, 0)}"
        if pred_name == "Lt":
            return f"{param_name} < {_arg_value(node, 0)}"
        if pred_name == "Ge":
            return f"{param_name} >= {_arg_value(node, 0)}"
        if pred_name == "Le":
            return f"{param_name} <= {_arg_value(node, 0)}"
        if pred_name == "MinLen":
            return f"len({param_name}) >= {_arg_value(node, 0)}"
        if pred_name == "MaxLen":
            return f"len({param_name}) <= {_arg_value(node, 0)}"
        if pred_name == "Matches":
            self._needs_re_import = True
            return f"re.match({_arg_value(node, 0)}, {param_name}) is not None"
        if pred_name == "And":
            parts = [
                self._build_predicate_expr(a.value, param_name)
                for a in node.args
                if self._build_predicate_expr(a.value, param_name) is not None
            ]
            if not parts:
                return "True"
            return " and ".join(f"({p})" for p in parts)
        if pred_name == "Or":
            parts = [
                self._build_predicate_expr(a.value, param_name)
                for a in node.args
                if self._build_predicate_expr(a.value, param_name) is not None
            ]
            if not parts:
                return "False"
            return " or ".join(f"({p})" for p in parts)
        if pred_name == "Not":
            inner = self._build_predicate_expr(node.args[0].value, param_name)
            if inner is None:
                return None
            return f"not ({inner})"
        if pred_name == "Interval":
            kw = {str(a.keyword.value): _expr_to_str(a.value) for a in node.args if a.keyword}
            parts = []
            if "gt" in kw and kw["gt"] != "None":
                parts.append(f"{param_name} > {kw['gt']}")
            if "ge" in kw and kw["ge"] != "None":
                parts.append(f"{param_name} >= {kw['ge']}")
            if "lt" in kw and kw["lt"] != "None":
                parts.append(f"{param_name} < {kw['lt']}")
            if "le" in kw and kw["le"] != "None":
                parts.append(f"{param_name} <= {kw['le']}")
            return " and ".join(f"({p})" for p in parts) if parts else "True"
        return None

    def _guards_for_function(self, node: cst.FunctionDef) -> list[cst.SimpleStatementLine]:
        guards: list[cst.SimpleStatementLine] = []
        all_params: list[cst.Param] = []
        all_params.extend(node.params.posonly_params)
        all_params.extend(node.params.params)
        all_params.extend(node.params.kwonly_params)
        if isinstance(node.params.star_arg, cst.Param):
            all_params.append(node.params.star_arg)
        if isinstance(node.params.star_kwarg, cst.Param):
            all_params.append(node.params.star_kwarg)

        for param in all_params:
            ann = self._is_annotated(param.annotation)
            if ann is None:
                continue

            param_name = param.name.value
            slices = ann.slice
            if len(slices) < 2:
                continue

            base_type = _type_to_str(slices[0].slice.value)
            pred_exprs: list[str] = []
            for se in slices[1:]:
                pred_node = se.slice.value
                # Some cases wrap the predicate in an Index node
                if isinstance(pred_node, cst.Index):
                    pred_node = pred_node.value
                expr = self._build_predicate_expr(pred_node, param_name)
                if expr is not None:
                    pred_exprs.append(expr)

            if not pred_exprs:
                continue

            combined = " and ".join(f"({e})" for e in pred_exprs)
            guard_code = (
                f"if not isinstance({param_name}, {base_type}) or not ({combined}):\n"
                f'    raise TypeError(f"Validation failed for {param_name}={{{param_name}}}")'
            )
            guards.append(cst.parse_statement(guard_code))
        return guards

    def leave_FunctionDef(
        self, original_node: cst.FunctionDef, updated_node: cst.FunctionDef
    ) -> cst.FunctionDef:
        guards = self._guards_for_function(updated_node)
        new_params = self._strip_annotated_params(updated_node.params)
        node = updated_node.with_changes(params=new_params)

        if not guards:
            return node

        body = node.body
        if isinstance(body, cst.SimpleStatementSuite):
            # Convert to IndentedBlock so we can inject guards
            new_body = cst.IndentedBlock(
                body=[cst.SimpleStatementLine(body=[stmt]) for stmt in body.body],
                header=cst.TrailingWhitespace(
                    whitespace=cst.SimpleWhitespace(""),
                    comment=None,
                    newline=cst.Newline(),
                ),
            )
            new_body = new_body.with_changes(body=guards + list(new_body.body))
            return node.with_changes(body=new_body)

        if isinstance(body, cst.IndentedBlock):
            new_body = body.with_changes(body=tuple(guards) + body.body)
            return node.with_changes(body=new_body)

        return node

    def _strip_annotated_params(self, params: cst.Parameters) -> cst.Parameters:
        return params.with_changes(
            posonly_params=[self._strip_annotated_param(p) for p in params.posonly_params],
            params=[self._strip_annotated_param(p) for p in params.params],
            kwonly_params=[self._strip_annotated_param(p) for p in params.kwonly_params],
            star_arg=self._strip_annotated_param(params.star_arg)
            if isinstance(params.star_arg, cst.Param)
            else params.star_arg,
            star_kwarg=self._strip_annotated_param(params.star_kwarg)
            if isinstance(params.star_kwarg, cst.Param)
            else params.star_kwarg,
        )

    def _strip_annotated_param(self, param: cst.Param) -> cst.Param:
        ann = self._is_annotated(param.annotation)
        if ann is None:
            return param
        slices = ann.slice
        if not slices:
            return param
        base_type = slices[0].slice.value
        return param.with_changes(annotation=cst.Annotation(annotation=base_type))

    def leave_Module(self, original_node: cst.Module, updated_node: cst.Module) -> cst.Module:
        body = list(updated_node.body)
        # Remove refined_py imports
        body = [stmt for stmt in body if not _is_refined_py_import(stmt)]

        if self._needs_re_import and not _has_re_import(body):
            import_re = cst.parse_statement("import re")
            insert_idx = _first_import_index(body)
            body.insert(insert_idx, import_re)

        return updated_node.with_changes(body=body)


def _expr_to_str(node: cst.BaseExpression) -> str:
    return cst.Module(body=[]).code_for_node(node)


def _type_to_str(node: cst.BaseExpression) -> str:
    return _expr_to_str(node)


def _arg_value(node: cst.Call, idx: int) -> str:
    return _expr_to_str(node.args[idx].value)


def _is_refined_py_import(stmt: cst.BaseStatement) -> bool:
    if not isinstance(stmt, cst.SimpleStatementLine):
        return False
    for child in stmt.body:
        if isinstance(child, cst.ImportFrom):
            if isinstance(child.module, cst.Name) and child.module.value == "refined_py":
                return True
        if isinstance(child, cst.Import):
            for alias in child.names:
                if isinstance(alias.name, cst.Name) and alias.name.value == "refined_py":
                    return True
    return False


def _has_re_import(body: list[cst.BaseStatement]) -> bool:
    for stmt in body:
        if not isinstance(stmt, cst.SimpleStatementLine):
            continue
        for child in stmt.body:
            if isinstance(child, cst.Import):
                for alias in child.names:
                    if isinstance(alias.name, cst.Name) and alias.name.value == "re":
                        return True
    return False


def _first_import_index(body: list[cst.BaseStatement]) -> int:
    for i, stmt in enumerate(body):
        if isinstance(stmt, cst.SimpleStatementLine) and any(
            isinstance(b, (cst.Import, cst.ImportFrom)) for b in stmt.body
        ):
            return i
    return 0


def transform(source: str) -> str:
    tree = cst.parse_module(source)
    transformer = _RefineTransformer()
    modified = tree.visit(transformer)
    return modified.code


def main() -> None:
    parser = _build_argparser()
    args = parser.parse_args()
    path = Path(args.path)
    if not path.is_file():
        print(f"File not found: {path}", file=sys.stderr)
        sys.exit(1)

    source = path.read_text()
    result = transform(source)

    if args.dry_run:
        diff = difflib.unified_diff(
            source.splitlines(keepends=True),
            result.splitlines(keepends=True),
            fromfile=str(path),
            tofile=str(path),
        )
        sys.stdout.writelines(diff)
    else:
        path.write_text(result)


def _build_argparser():
    import argparse

    parser = argparse.ArgumentParser(
        description="Generate inline validation guards from Annotated predicates"
    )
    parser.add_argument("path", help="Path to Python source file")
    parser.add_argument("--dry-run", action="store_true", help="Print diff without modifying file")
    return parser


if __name__ == "__main__":
    main()
