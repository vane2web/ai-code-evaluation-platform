"""Security analysis: detect common unsafe patterns in Python code.

Pattern-based (AST + regex) checks only — the analysed code is never
executed. Each finding carries a risk level and a concrete
recommendation, matching the spec's Security Analysis feature.
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass


@dataclass
class SecurityFindingData:
    risk_level: str  # low | medium | high | critical
    category: str
    description: str
    line_number: int | None
    recommendation: str


# (pattern, risk, category, description, recommendation)
_SECRET_PATTERNS = [
    (
        re.compile(
            r"""(?i)(api[_-]?key|password|passwd|secret|token)\s*=\s*['"][^'"]{4,}['"]"""
        ),
        "high",
        "Hardcoded secret",
        "A credential appears to be hard-coded in the source.",
        "Move the credential to an environment variable or a secret "
        "manager and never commit it.",
    ),
    (
        re.compile(r"""(?i)(aws_access_key_id|aws_secret_access_key)\s*=\s*['"]"""),
        "critical",
        "Hardcoded cloud credential",
        "Cloud credentials appear to be hard-coded in the source.",
        "Remove the credentials, rotate them, and load them from a "
        "secret manager.",
    ),
]

_RISK_ORDER = {"low": 0, "medium": 1, "high": 2, "critical": 3}


def _node_line(node: ast.AST) -> int | None:
    return getattr(node, "lineno", None)


def _dotted_name(node: ast.AST) -> str:
    """Return the dotted name of a call target, e.g. ``os.system``."""
    parts: list[str] = []
    current = node
    while isinstance(current, ast.Attribute):
        parts.append(current.attr)
        current = current.value
    if isinstance(current, ast.Name):
        parts.append(current.id)
    return ".".join(reversed(parts))


def analyze_security(source: str) -> list[SecurityFindingData]:
    findings: list[SecurityFindingData] = []

    def add(risk, category, description, line, recommendation):
        findings.append(
            SecurityFindingData(risk, category, description, line, recommendation)
        )

    try:
        tree = ast.parse(source)
    except SyntaxError:
        # A file that does not parse cannot be AST-checked; the static
        # analyser already reports the syntax error.
        tree = None

    if tree is not None:
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = _dotted_name(node.func)
            line = _node_line(node)

            if name in {"eval", "exec"}:
                add(
                    "critical",
                    "Code injection",
                    f"Use of {name}() executes arbitrary code from a string.",
                    line,
                    "Avoid eval()/exec(); parse input with ast.literal_eval "
                    "or a proper parser instead.",
                )
            elif name in {"os.system", "os.popen"}:
                add(
                    "high",
                    "Command injection",
                    f"{name}() runs a shell command; unsanitized input "
                    "can lead to command injection.",
                    line,
                    "Use subprocess.run() with an argument list and "
                    "shell=False, and validate all inputs.",
                )
            elif name == "subprocess.Popen" or name.startswith("subprocess."):
                for kw in node.keywords:
                    if kw.arg == "shell" and isinstance(kw.value, ast.Constant) \
                            and kw.value.value is True:
                        add(
                            "high",
                            "Command injection",
                            "subprocess called with shell=True.",
                            line,
                            "Remove shell=True and pass the command as a "
                            "list of arguments.",
                        )
            elif name in {"pickle.load", "pickle.loads", "marshal.load",
                          "marshal.loads", "yaml.load"}:
                add(
                    "high",
                    "Unsafe deserialization",
                    f"{name}() can execute arbitrary code when loading "
                    "untrusted data.",
                    line,
                    "Use a safe format (JSON) or yaml.safe_load() / "
                    "a restricted unpickler for untrusted data.",
                )
            elif name == "hashlib.md5" or name == "hashlib.sha1":
                add(
                    "low",
                    "Weak cryptography",
                    f"{name}() uses a hash that is broken for security "
                    "purposes.",
                    line,
                    "Use hashlib.sha256() or stronger for security "
                    "sensitive hashing.",
                )
            elif name in {"random.random", "random.randint", "random.choice"}:
                add(
                    "low",
                    "Weak randomness",
                    "random module used; it is not cryptographically secure.",
                    line,
                    "Use the secrets module for tokens, passwords or "
                    "security-sensitive randomness.",
                )
            elif name == "input":
                # Only flag when the result flows into a dangerous call;
                # handled conservatively: flagging plain input() would be
                # noisy, so it is skipped here.
                continue

            # SQL string building: "SELECT ..." % var / .format() / f-string
            if name in {"str.format", "format"}:
                continue

        # SQL injection heuristic: string concatenation / formatting that
        # builds a query and passes it to a cursor execute call.
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and _dotted_name(node.func).endswith(
                ".execute"
            ):
                if node.args:
                    arg = node.args[0]
                    if isinstance(arg, (ast.BinOp, ast.JoinedStr, ast.Call)):
                        add(
                            "high",
                            "SQL injection",
                            "SQL query appears to be built from string "
                            "formatting/concatenation instead of parameters.",
                            _node_line(node),
                            "Use parameterised queries "
                            "(cursor.execute(sql, params)).",
                        )

    # Regex-based checks on the raw source (work even on unparsable code).
    for pattern, risk, category, description, recommendation in _SECRET_PATTERNS:
        for match in pattern.finditer(source):
            line_no = source[: match.start()].count("\n") + 1
            add(risk, category, description, line_no, recommendation)

    # Deduplicate identical (category, line) findings, keeping the
    # highest risk.
    dedup: dict[tuple[str, int | None], SecurityFindingData] = {}
    for finding in findings:
        key = (finding.category, finding.line_number)
        existing = dedup.get(key)
        if existing is None or _RISK_ORDER[finding.risk_level] > _RISK_ORDER[
            existing.risk_level
        ]:
            dedup[key] = finding
    return sorted(
        dedup.values(),
        key=lambda f: (-_RISK_ORDER[f.risk_level], f.line_number or 0),
    )


def security_score_from_findings(
    findings: list[SecurityFindingData],
) -> float:
    """0-100 score: critical/high findings cost the most."""
    penalty = {"critical": 40, "high": 20, "medium": 8, "low": 3}
    score = 100.0
    for finding in findings:
        score -= penalty.get(finding.risk_level, 0)
    return max(0.0, score)
