"""Tests for the AST-based static analyser."""

from app.engine.static_analysis import analyze_static

CLEAN_CODE = '''"""Module docstring."""


def add(a, b):
    """Add two numbers."""
    return a + b


def main():
    """Run the demo."""
    print(add(1, 2))
'''


def test_clean_code_parses_and_scores_well():
    result = analyze_static(CLEAN_CODE)
    assert result.parse_ok
    assert result.num_functions == 2
    assert result.docstring_coverage == 1.0
    assert result.max_complexity == 1


def test_syntax_error_is_reported_not_raised():
    result = analyze_static("def broken(:\n  pass")
    assert not result.parse_ok
    assert result.syntax_error is not None
    assert any("Syntax error" in issue for issue in result.issues)


def test_complexity_counts_branches():
    code = '''def classify(x):
    """Classify x."""
    if x > 0:
        return "positive"
    elif x < 0:
        return "negative"
    else:
        return "zero"
'''
    result = analyze_static(code)
    assert result.num_functions == 1
    # 1 base + if + elif = 3
    assert result.functions[0].complexity == 3


def test_long_function_is_flagged():
    body = "\n".join(f"    x{i} = {i}" for i in range(60))
    code = f"def long_fn():\n    x0 = 0\n{body}\n    return x0\n"
    result = analyze_static(code)
    assert "long_fn" in result.long_functions
    assert any("long_fn" in issue for issue in result.issues)


def test_missing_docstring_flagged():
    result = analyze_static("def f():\n    return 1\n")
    assert result.docstring_coverage == 0.0
    assert any("docstring" in issue for issue in result.issues)
