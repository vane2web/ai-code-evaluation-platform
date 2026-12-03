"""Static analysis of submitted Python source code (AST-based).

Produces structural metrics, a cyclomatic-complexity estimate, and a
list of maintainability / readability observations. Pure function —
no I/O, no execution of the analysed code.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass, field


@dataclass
class FunctionMetrics:
    name: str
    line_number: int
    complexity: int
    lines: int
    has_docstring: bool


@dataclass
class StaticAnalysisResult:
    parse_ok: bool
    syntax_error: str | None = None
    total_lines: int = 0
    code_lines: int = 0
    comment_lines: int = 0
    blank_lines: int = 0
    num_functions: int = 0
    num_classes: int = 0
    num_imports: int = 0
    avg_complexity: float = 0.0
    max_complexity: int = 0
    docstring_coverage: float = 0.0  # 0..1 of functions/classes with docstrings
    long_functions: list[str] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)
    functions: list[FunctionMetrics] = field(default_factory=list)

    @property
    def quality_signals(self) -> dict:
        return {
            "total_lines": self.total_lines,
            "code_lines": self.code_lines,
            "num_functions": self.num_functions,
            "num_classes": self.num_classes,
            "avg_complexity": round(self.avg_complexity, 2),
            "max_complexity": self.max_complexity,
            "docstring_coverage": round(self.docstring_coverage, 2),
            "long_functions": self.long_functions,
            "issues": self.issues,
        }


# AST node types that add a branch (and therefore +1 complexity).
_BRANCH_NODES = (
    ast.If,
    ast.For,
    ast.While,
    ast.And,
    ast.Or,
    ast.ExceptHandler,
    ast.With,
    ast.Assert,
    ast.comprehension,
)


def _function_complexity(node: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    complexity = 1
    for child in ast.walk(node):
        if isinstance(child, _BRANCH_NODES):
            complexity += 1
        elif isinstance(child, ast.IfExp):
            complexity += 1
    return complexity


def _count_lines(source: str) -> tuple[int, int, int]:
    total = code = comment = 0
    for line in source.splitlines():
        stripped = line.strip()
        total += 1
        if not stripped:
            continue
        if stripped.startswith("#"):
            comment += 1
        else:
            code += 1
    return total, code, comment


def analyze_static(source: str) -> StaticAnalysisResult:
    """Analyse *source* without executing it."""
    total, code_lines, comment_lines = _count_lines(source)
    result = StaticAnalysisResult(
        parse_ok=False,
        total_lines=total,
        code_lines=code_lines,
        comment_lines=comment_lines,
        blank_lines=total - code_lines - comment_lines,
    )

    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        result.syntax_error = f"{exc.msg} (line {exc.lineno})"
        result.issues.append(f"Syntax error: {result.syntax_error}")
        return result

    result.parse_ok = True

    documented = 0
    documented_total = 0
    complexities: list[int] = []

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            result.num_functions += 1
            documented_total += 1
            has_doc = ast.get_docstring(node) is not None
            documented += int(has_doc)
            complexity = _function_complexity(node)
            complexities.append(complexity)
            end = getattr(node, "end_lineno", node.lineno) or node.lineno
            length = end - node.lineno + 1
            result.functions.append(
                FunctionMetrics(
                    name=node.name,
                    line_number=node.lineno,
                    complexity=complexity,
                    lines=length,
                    has_docstring=has_doc,
                )
            )
            if length > 50:
                result.long_functions.append(node.name)
                result.issues.append(
                    f"Function '{node.name}' is {length} lines long "
                    "(consider splitting it)."
                )
            if not has_doc:
                result.issues.append(
                    f"Function '{node.name}' has no docstring."
                )
        elif isinstance(node, ast.ClassDef):
            result.num_classes += 1
            documented_total += 1
            documented += int(ast.get_docstring(node) is not None)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            result.num_imports += 1

    if complexities:
        result.avg_complexity = sum(complexities) / len(complexities)
        result.max_complexity = max(complexities)
        if result.max_complexity > 10:
            result.issues.append(
                f"Highest cyclomatic complexity is {result.max_complexity} "
                "(> 10: hard to test and maintain)."
            )
    if documented_total:
        result.docstring_coverage = documented / documented_total
    if result.num_functions == 0 and result.code_lines > 0:
        result.issues.append("No functions defined; code is a flat script.")

    return result
