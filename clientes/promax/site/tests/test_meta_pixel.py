"""Testes do Pixel da Meta, CTAs de WhatsApp e Política de Privacidade."""
from __future__ import annotations

import os
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PUBLICAS = ["/", "/faq", "/termos", "/privacidade", "/cancelamento"]
INTERNAS = ["/ads", "/ads/brief"]
PIXEL_ID = "123456789012345"


class _Ctas(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ctas: list[dict[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "a":
            return
        dados = {k: (v or "") for k, v in attrs}
        href = dados.get("href", "")
        if "wa.me/" in href:
            self.ctas.append(dados)


def _client(monkeypatch: pytest.MonkeyPatch, pixel: str | None) -> TestClient:
    if pixel is None:
        monkeypatch.delenv("META_PIXEL_ID", raising=False)
    else:
        monkeypatch.setenv("META_PIXEL_ID", pixel)
    from app.main import app

    return TestClient(app)


def _html(client: TestClient, caminho: str) -> str:
    resp = client.get(caminho)
    assert resp.status_code == 200, caminho
    return resp.text


def _ctas(html: str) -> list[dict[str, str]]:
    parser = _Ctas()
    parser.feed(html)
    return parser.ctas


@pytest.mark.parametrize("caminho", PUBLICAS)
def test_paginas_publicas_sem_pixel(monkeypatch: pytest.MonkeyPatch, caminho: str) -> None:
    html = _html(_client(monkeypatch, None), caminho)
    assert "fbevents.js" not in html
    assert "fbq('init'" not in html
    assert 'fbq("init"' not in html
    assert "facebook.com/tr?id=" not in html
    assert "cookie-banner" in html
    assert "Preferências de cookies" in html
    assert "meta-pixel.js" in html


@pytest.mark.parametrize("caminho", PUBLICAS)
def test_paginas_publicas_pixel_vazio(monkeypatch: pytest.MonkeyPatch, caminho: str) -> None:
    html = _html(_client(monkeypatch, ""), caminho)
    assert "fbevents.js" not in html
    assert "fbq('init', '')" not in html
    assert 'fbq("init", "")' not in html


@pytest.mark.parametrize("caminho", PUBLICAS)
def test_paginas_publicas_com_pixel(monkeypatch: pytest.MonkeyPatch, caminho: str) -> None:
    html = _html(_client(monkeypatch, PIXEL_ID), caminho)
    assert "fbevents.js" in html
    assert PIXEL_ID in html
    assert "fbq('init', PIXEL_ID)" in html or f"fbq('init', '{PIXEL_ID}')" in html
    assert "PageView" in html
    assert "content_name: window.location.pathname" in html
    assert f"facebook.com/tr?id={PIXEL_ID}&ev=PageView&noscript=1" in html
    assert "CompleteRegistration" not in html
    assert "Purchase" not in html


@pytest.mark.parametrize("caminho", INTERNAS)
def test_paginas_internas_sem_pixel(monkeypatch: pytest.MonkeyPatch, caminho: str) -> None:
    html = _html(_client(monkeypatch, PIXEL_ID), caminho)
    assert "fbevents.js" not in html
    assert "fbq(" not in html
    assert "meta-pixel.js" not in html
    assert "cookie-banner" not in html
    assert PIXEL_ID not in html


def test_head_publico_sem_pixel(monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client(monkeypatch, None)
    for caminho in PUBLICAS:
        resp = client.head(caminho)
        assert resp.status_code == 200, caminho


def test_ctas_whatsapp_marcados(monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client(monkeypatch, PIXEL_ID)
    vistos: set[tuple[str, str]] = set()
    planos = {
        "anual": ("Plano Anual", "118.80", "anual"),
        "semestral": ("Plano Semestral", "89.40", "semestral"),
        "mensal": ("Plano Mensal", "19.90", "mensal"),
    }
    encontrou_planos = set()
    encontrou_lead = False
    encontrou_contact = False

    for caminho in PUBLICAS:
        html = _html(client, caminho)
        assert "Purchase" not in html
        assert 'data-meta-event="Purchase"' not in html
        ctas = _ctas(html)
        assert ctas, f"nenhum CTA de WhatsApp em {caminho}"
        for cta in ctas:
            evento = cta.get("data-meta-event", "")
            local = cta.get("data-button-location", "")
            assert evento in {"Lead", "Contact", "InitiateCheckout"}, (caminho, cta)
            assert local, (caminho, cta)
            chave = (caminho, local)
            assert chave not in vistos, f"button_location repetido: {chave}"
            vistos.add(chave)
            href = cta.get("href", "")
            texto_href = href.lower()
            assert cta.get("target") == "_blank", (caminho, cta)
            assert "noopener" in cta.get("rel", ""), (caminho, cta)
            if evento == "Lead":
                encontrou_lead = True
                assert "teste" in texto_href or "gr%c3%a1tis" in texto_href or "gratis" in texto_href
                assert cta.get("data-content-category") == "whatsapp_teste"
            if evento == "Contact":
                encontrou_contact = True
                assert cta.get("data-content-category") == "whatsapp_suporte"
                assert "assinar" not in texto_href
            if evento == "InitiateCheckout":
                ids = cta.get("data-content-ids", "")
                assert ids in planos, cta
                nome, valor, ids_exatos = planos[ids]
                assert cta.get("data-content-name") == nome
                assert cta.get("data-value") == valor
                assert cta.get("data-currency") == "BRL"
                assert ids == ids_exatos
                encontrou_planos.add(ids)
            if "d%c3%bavidas" in texto_href or "duvida" in texto_href or "ajudar" in texto_href:
                assert evento == "Contact", cta
            if "assinar" in texto_href:
                assert evento == "InitiateCheckout", cta

    assert encontrou_lead
    assert encontrou_contact
    assert encontrou_planos == {"anual", "semestral", "mensal"}


def test_botoes_suporte_nunca_lead(monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client(monkeypatch, None)
    for caminho in PUBLICAS:
        for cta in _ctas(_html(client, caminho)):
            href = cta.get("href", "").lower()
            local = cta.get("data-button-location", "")
            if local in {"flutuante", "rodape"} or "d%c3%bavidas" in href or "ajudar" in href:
                assert cta.get("data-meta-event") == "Contact"
                assert cta.get("data-meta-event") != "Lead"


def test_privacidade_cookies_pixel_lgpd(monkeypatch: pytest.MonkeyPatch) -> None:
    html = _html(_client(monkeypatch, None), "/privacidade")
    texto = html.lower()
    for trecho in [
        "cookies",
        "pixel da meta",
        "remarketing",
        "medição",
        "lgpd",
        "direitos do titular",
        "recusar",
        "master-tv video cabo ltda",
        "71.144.083/0003-00",
        "atendimento@viralmedia.vip",
    ]:
        assert trecho in texto, trecho
    for proibido in ["iptv", "p2p", "m3u"]:
        assert proibido not in texto


def test_ctas_whatsapp_nova_aba(monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client(monkeypatch, PIXEL_ID)
    for caminho in PUBLICAS:
        ctas = _ctas(_html(client, caminho))
        assert ctas, f"nenhum CTA de WhatsApp em {caminho}"
        for cta in ctas:
            assert cta.get("target") == "_blank", (caminho, cta)
            rel = cta.get("rel", "")
            assert "noopener" in rel.split(), (caminho, cta)


def test_js_eventos_obrigatorios() -> None:
    js = (ROOT / "app" / "static" / "meta-pixel.js").read_text(encoding="utf-8")
    assert "ViewContent" in js
    assert "Planos Promax Stream" in js
    assert "IntersectionObserver" in js
    assert "InitiateCheckout" in js
    assert "Teste grátis 4 horas" in js
    assert "whatsapp_teste" in js
    assert "Suporte WhatsApp" in js
    assert "whatsapp_suporte" in js
    assert "consent" in js and "revoke" in js
    assert "promax_cookie_consent" in js
    assert "Purchase" not in js
    assert "CompleteRegistration" not in js
    home = (ROOT / "app" / "index.html").read_text(encoding="utf-8")
    assert 'id="planos"' in home
    assert "118.80" in home and "89.40" in home and "19.90" in home
    assert 'data-content-ids="anual"' in home
    assert 'data-content-ids="semestral"' in home
    assert 'data-content-ids="mensal"' in home
    assert "Assinar Anual" in home and "Assinar Semestral" in home and "Assinar Mensal" in home


def test_viewcontent_observer_mobile_safe() -> None:
    js = (ROOT / "app" / "static" / "meta-pixel.js").read_text(encoding="utf-8")
    home = (ROOT / "app" / "index.html").read_text(encoding="utf-8")
    assert 'id="planos"' in home
    assert "<h2>Planos e preços</h2>" in home
    assert "threshold: 0.25" not in js
    assert "querySelector(\"h2\")" in js
    assert "threshold: 0.01" in js
    assert "rootMargin" in js
    assert "0px 0px -20% 0px" in js
    assert "getBoundingClientRect" in js
    assert "jaVisivel" in js
    assert "data-content-ids" in js
    assert "content_ids" in js
    assert "button_location" in js


def test_pixel_id_invalido_nao_carrega(monkeypatch: pytest.MonkeyPatch) -> None:
    html = _html(_client(monkeypatch, "abc"), "/")
    assert "fbevents.js" not in html
    html = _html(_client(monkeypatch, "   "), "/")
    assert "fbevents.js" not in html
