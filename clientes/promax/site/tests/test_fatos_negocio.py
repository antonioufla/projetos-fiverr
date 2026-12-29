"""Consistência de endereço, operador e fatos comerciais nas páginas públicas."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PUBLICAS = ["/", "/faq", "/termos", "/privacidade", "/cancelamento"]
TODAS = PUBLICAS + ["/ads", "/ads/brief"]
LINKS = [
    "/termos",
    "/termos/",
    "/termos.html",
    "/privacidade",
    "/privacidade/",
    "/privacidade.html",
    "/cancelamento",
    "/cancelamento/",
    "/faq",
    "/faq/",
]
ENDERECO = "Rua Goiás, 1134, Centro, Divinópolis/MG"
ENDERECO_ANTIGO = [
    "Rua Goiás, 626",
    "sala 305",
    "CEP 35500-001",
    "Rua Goiás, 261",
    "Sala 401",
    "Belo Horizonte",
    "CEP 30190-030",
    "35500",
    "30190",
]
OPERADORA = [
    "MASTER-TV VIDEO CABO LTDA",
    "71.144.083/0003-00",
    ENDERECO,
    "atendimento@viralmedia.vip",
    "+55 31 95348-0200",
    "todos os dias, das 08:00 às 22:00",
]


def _client() -> TestClient:
    from app.main import app

    return TestClient(app)


def _html(caminho: str) -> str:
    resp = _client().get(caminho, follow_redirects=False)
    assert resp.status_code == 200, (caminho, resp.status_code, resp.headers.get("location"))
    return resp.text


@pytest.mark.parametrize("caminho", TODAS)
def test_endereco_unico_e_sem_cep(caminho: str) -> None:
    html = _html(caminho)
    assert ENDERECO in html
    for antigo in ENDERECO_ANTIGO:
        assert antigo not in html, (caminho, antigo)
    assert "sala 305" not in html.lower()
    assert "sala 401" not in html.lower()
    assert "CEP" not in html


@pytest.mark.parametrize("caminho", TODAS)
def test_bloco_operador_e_horario(caminho: str) -> None:
    html = _html(caminho)
    for trecho in OPERADORA:
        assert trecho in html, (caminho, trecho)
    assert "08h" not in html
    assert "22h" not in html


@pytest.mark.parametrize("caminho", LINKS)
def test_links_legais_com_e_sem_barra(caminho: str) -> None:
    resp = _client().get(caminho, follow_redirects=False)
    assert resp.status_code == 200, (caminho, resp.status_code)


@pytest.mark.parametrize("caminho", PUBLICAS)
def test_links_rodape_presentes(caminho: str) -> None:
    html = _html(caminho)
    for href in ["/termos", "/privacidade", "/cancelamento", "/faq"]:
        assert f'href="{href}"' in html, (caminho, href)


def test_fatos_comerciais_home_faq_termos() -> None:
    home = _html("/")
    faq = _html("/faq")
    termos = _html("/termos")
    for html in (home, faq, termos):
        assert "100 Mbps" in html
        assert "15 Mbps" not in html
        assert "mínimo de 100 Mbps" not in html
        assert "mínima de 100 Mbps" not in html
        assert "velocidade mínima" not in html
        assert "no mínimo 100 Mbps" not in html
        baixo = html.lower()
        assert "internet recomendada de 100 mbps" in baixo or "recomendamos internet de 100 mbps" in baixo
        assert "R$ 9,90" in html
        assert "R$ 118,80" in html
        assert "R$ 14,90" in html
        assert "R$ 89,40" in html
        assert "R$ 19,90" in html
        assert "Smart TV" in html
        assert "TV Box" in html
        assert "3 TVs" in html
        assert "celular" not in html.lower()
        assert "tablet" not in html.lower()
        assert "computador" not in html.lower()
    assert "MASTER-TV VIDEO CABO LTDA, CNPJ 71.144.083/0003-00" in home
    assert "MASTER-TV VIDEO CABO LTDA, CNPJ 71.144.083/0003-00" in faq
    assert "MASTER-TV VIDEO CABO LTDA, CNPJ 71.144.083/0003-00" in termos
    assert "7 dias corridos" in home
    assert "10 dias úteis" in home
    assert "7 dias corridos" in faq
    assert "10 dias úteis" in faq
    assert "7 dias corridos" in termos
    assert "10 dias úteis" in termos
    cancel = _html("/cancelamento")
    assert "7 dias corridos" in cancel
    assert "10 dias úteis" in cancel
    assert "não há devolução proporcional dos meses restantes" in cancel
    assert "não há devolução proporcional dos meses restantes" in faq


def test_arquivos_do_app_sem_endereco_antigo() -> None:
    proibidos = [
        "Rua Goiás, 626",
        "sala 305",
        "CEP 35500-001",
        "Rua Goiás, 261",
        "Sala 401",
        "Belo Horizonte/MG",
        "CEP 30190-030",
        "15 Mbps",
        "08h às 22h",
        "mínimo de 100 Mbps",
        "mínima de 100 Mbps",
        "velocidade mínima",
        "no mínimo 100 Mbps",
        "Internet mínima",
        "internet mínima",
    ]
    for caminho in (ROOT / "app").rglob("*"):
        if not caminho.is_file():
            continue
        if caminho.suffix.lower() not in {".html", ".md", ".py", ".json", ".txt", ".js", ".css"}:
            continue
        texto = caminho.read_text(encoding="utf-8")
        for trecho in proibidos:
            assert trecho not in texto, (caminho, trecho)
