from nightbuild.redactor import redact_secrets


def test_redacts_common_api_keys_and_tokens():
    raw = (
        "OPENAI_API_KEY=sk-proj-abc1234567890XYZ987654\n"
        "ANTHROPIC_API_KEY=sk-ant-api03-secretvalue12345678\n"
        "ghp_1234567890abcdefghijklmnopQRSTUV\n"
        "AKIAIOSFODNN7EXAMPLE\n"
        "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.abc.def\n"
    )
    cleaned = redact_secrets(raw)
    assert "sk-proj-" not in cleaned
    assert "sk-ant-" not in cleaned
    assert "ghp_" not in cleaned
    assert "AKIAIOSFODNN7EXAMPLE" not in cleaned
    assert "eyJhbGciOiJIUzI1NiI" not in cleaned
    assert "[redacted]" in cleaned


def test_redacts_emails_and_private_keys_while_preserving_normal_text():
    raw = (
        "- [ ] Fix webhook retry for alice.builder@example.com\n"
        "-----BEGIN RSA PRIVATE KEY-----\n"
        "MIIEowIBAAKCAQEA1234567890\n"
        "-----END RSA PRIVATE KEY-----\n"
        "Keep regular TODO text intact."
    )
    cleaned = redact_secrets(raw)
    assert "alice.builder@example.com" not in cleaned
    assert "MIIEowIBAAKCAQEA1234567890" not in cleaned
    assert "Fix webhook retry for [redacted]" in cleaned
    assert "Keep regular TODO text intact." in cleaned
