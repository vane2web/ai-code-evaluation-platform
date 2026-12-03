"""Tests for the security analyser."""

from app.engine.security import analyze_security, security_score_from_findings


def test_eval_is_critical():
    findings = analyze_security('x = eval("1 + 1")\n')
    assert any(
        f.category == "Code injection" and f.risk_level == "critical"
        for f in findings
    )


def test_os_system_is_high():
    findings = analyze_security('import os\nos.system("ls")\n')
    assert any(
        f.category == "Command injection" and f.risk_level == "high"
        for f in findings
    )


def test_hardcoded_secret_detected():
    findings = analyze_security('api_key = "sk-test-0000000000"\n')
    assert any(f.category == "Hardcoded secret" for f in findings)


def test_pickle_load_is_high():
    findings = analyze_security('import pickle\npickle.loads(data)\n')
    assert any(f.category == "Unsafe deserialization" for f in findings)


def test_sql_string_building_flagged():
    code = (
        "cursor.execute(\"SELECT * FROM users WHERE id = '%s'\" % user_id)\n"
    )
    findings = analyze_security(code)
    assert any(f.category == "SQL injection" for f in findings)


def test_clean_code_has_no_findings():
    code = '''"""Safe code."""\n\n\ndef add(a, b):\n    """Add."""\n    return a + b\n'''
    assert analyze_security(code) == []


def test_score_penalises_critical_findings():
    findings = analyze_security('eval("x")\n')
    assert security_score_from_findings(findings) == 60.0
    assert security_score_from_findings([]) == 100.0
