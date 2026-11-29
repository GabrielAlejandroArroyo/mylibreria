from scripts.validar_sync_estado import validate_sync_state


def test_validate_sync_state_ok() -> None:
    ok, msg = validate_sync_state(
        {
            "ultima_sync": "2026-11-29T12:00:00+00:00",
            "conocidos": ["a"],
            "nuevos": ["b"],
        }
    )
    assert ok is True
    assert msg == "ok"


def test_validate_sync_state_missing_ultima() -> None:
    ok, msg = validate_sync_state({"conocidos": []})
    assert ok is False
    assert "ultima_sync" in msg