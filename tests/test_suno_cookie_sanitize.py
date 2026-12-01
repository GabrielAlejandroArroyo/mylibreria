from suno_cliente import normalize_cookie, sanitize_cookie_raw


def test_sanitize_strips_env_prefix():
    raw = "SUNO_COOKIE=__client=eyJabc.def"
    assert sanitize_cookie_raw(raw) == "__client=eyJabc.def"
    assert normalize_cookie(raw) == "__client=eyJabc.def"


def test_sanitize_jwt_only():
    assert normalize_cookie("eyJhbGci.test") == "__client=eyJhbGci.test"


def test_sanitize_strips_quotes_and_newlines():
    raw = '"__client=eyJx"\n'
    assert normalize_cookie(raw) == "__client=eyJx"