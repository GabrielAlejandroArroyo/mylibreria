from __future__ import annotations

from datetime import datetime, timedelta, timezone

from catalog_nuevos import NUEVOS_RECENT_DAYS, dias_nuevos, es_tema_reciente


def test_reciente_dentro_de_ventana() -> None:
    creado = (datetime.now(timezone.utc) - timedelta(days=3)).isoformat().replace("+00:00", "Z")
    assert es_tema_reciente(creado) is True


def test_no_reciente_fuera_de_ventana() -> None:
    creado = (datetime.now(timezone.utc) - timedelta(days=NUEVOS_RECENT_DAYS + 2)).isoformat().replace("+00:00", "Z")
    assert es_tema_reciente(creado) is False


def test_dias_nuevos_respeta_env(monkeypatch) -> None:
    monkeypatch.setenv("NUEVOS_DIAS", "30")
    assert dias_nuevos() == 30


def test_es_tema_reciente_usa_dias_custom() -> None:
    creado = (datetime.now(timezone.utc) - timedelta(days=20)).isoformat().replace("+00:00", "Z")
    assert es_tema_reciente(creado, dias=30) is True
    assert es_tema_reciente(creado, dias=10) is False