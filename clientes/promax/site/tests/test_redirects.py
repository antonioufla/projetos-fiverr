"""Redirecionamentos permanentes das URLs amigáveis de FAQ e cancelamento."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

REDIRECTS = [
    ("/perguntas-frequentes", "/faq"),
    ("/perguntas-frequentes/", "/faq"),
    ("/cancelamento-e-reembolso", "/cancelamento"),
    ("/cancelamento-e-reembolso/", "/cancelamento"),
]


def _client() -> TestClient:
    from app.main import app

    return TestClient(app)


@pytest.mark.parametrize("origem,destino", REDIRECTS)
@pytest.mark.parametrize("metodo", ["GET", "HEAD"])
def test_redirect_301(origem: str, destino: str, metodo: str) -> None:
    resp = _client().request(metodo, origem, follow_redirects=False)
    assert resp.status_code == 301, (origem, metodo, resp.status_code)
    assert resp.headers["location"].endswith(destino), (origem, resp.headers.get("location"))


@pytest.mark.parametrize("origem,destino", REDIRECTS)
def test_redirect_chega_na_pagina(origem: str, destino: str) -> None:
    resp = _client().get(origem, follow_redirects=True)
    assert resp.status_code == 200, origem
    if destino == "/faq":
        assert "Perguntas frequentes" in resp.text
    else:
        assert "Cancelamento e reembolso" in resp.text
