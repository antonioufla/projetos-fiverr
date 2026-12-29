"""Promax Stream: landing estatica de upsell, servida com o prefixo (ROOT_PATH) aplicado."""
import html
import io
import json
import mimetypes
import os
import re
import zipfile
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from app.meta_pixel import injetar_pagina_publica

AQUI = Path(__file__).parent
ADS = AQUI / "static" / "ads"
BRIEF_MD = ADS / "brief-promax-llm.md"
BRIEF_DOCX = ADS / "brief-promax-llm.docx"
VERSAO = os.getenv("VERSAO", "dev")
BASE = os.getenv("ROOT_PATH", "").rstrip("/")
GET_HEAD = ["GET", "HEAD"]
NOINDEX = {"X-Robots-Tag": "noindex, nofollow"}

mimetypes.add_type("video/mp4", ".mp4")
mimetypes.add_type("image/jpeg", ".jpg")
mimetypes.add_type("image/jpeg", ".jpeg")
mimetypes.add_type("text/markdown; charset=utf-8", ".md")
mimetypes.add_type(
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".docx",
)

app = FastAPI(title="Promax Stream", docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=AQUI / "static"), name="static")


def _render(nome: str, extra: dict | None = None) -> str:
    html_pagina = (AQUI / nome).read_text(encoding="utf-8")
    html_pagina = html_pagina.replace("{{BASE}}", BASE).replace("{{VERSAO}}", VERSAO)
    if extra:
        for chave, valor in extra.items():
            html_pagina = html_pagina.replace("{{" + chave + "}}", valor)
    return injetar_pagina_publica(html_pagina, nome, BASE, VERSAO)


def _manifesto() -> dict:
    return json.loads((ADS / "manifest.json").read_text(encoding="utf-8"))


def _inline_md(texto: str) -> str:
    partes: list[str] = []
    resto = texto
    while resto:
        m = re.search(r"`([^`]+)`|\*\*(.+?)\*\*|\*(.+?)\*", resto)
        if not m:
            partes.append(html.escape(resto))
            break
        partes.append(html.escape(resto[: m.start()]))
        if m.group(1) is not None:
            partes.append(f"<code>{html.escape(m.group(1))}</code>")
        elif m.group(2) is not None:
            partes.append(f"<strong>{html.escape(m.group(2))}</strong>")
        else:
            partes.append(f"<em>{html.escape(m.group(3))}</em>")
        resto = resto[m.end() :]
    return "".join(partes)


def _celulas_tabela(linha: str) -> list[str]:
    bruto = linha.strip()
    if bruto.startswith("|"):
        bruto = bruto[1:]
    if bruto.endswith("|"):
        bruto = bruto[:-1]
    return [c.strip() for c in bruto.split("|")]


def _eh_separador_tabela(linha: str) -> bool:
    celulas = _celulas_tabela(linha)
    return bool(celulas) and all(re.fullmatch(r":?-{3,}:?", c.replace(" ", "")) for c in celulas)


def _md_para_html(markdown: str) -> str:
    linhas = markdown.replace("\r\n", "\n").split("\n")
    saida: list[str] = []
    i = 0
    lista: str | None = None
    secao_alerta = False

    def fechar_lista() -> None:
        nonlocal lista
        if lista:
            saida.append(f"</{lista}>")
            lista = None

    def fechar_alerta() -> None:
        nonlocal secao_alerta
        if secao_alerta:
            saida.append("</div>")
            secao_alerta = False

    while i < len(linhas):
        linha = linhas[i]
        stripped = linha.strip()

        if stripped.startswith("```"):
            fechar_lista()
            i += 1
            bloco: list[str] = []
            while i < len(linhas) and not linhas[i].strip().startswith("```"):
                bloco.append(linhas[i])
                i += 1
            if i < len(linhas):
                i += 1
            saida.append("<pre><code>" + html.escape("\n".join(bloco)) + "</code></pre>")
            continue

        if stripped.startswith("|") and i + 1 < len(linhas) and _eh_separador_tabela(linhas[i + 1]):
            fechar_lista()
            cabeca = _celulas_tabela(stripped)
            i += 2
            corpo: list[list[str]] = []
            while i < len(linhas) and linhas[i].strip().startswith("|"):
                corpo.append(_celulas_tabela(linhas[i]))
                i += 1
            thead = "".join(f"<th>{_inline_md(c)}</th>" for c in cabeca)
            rows = []
            for row in corpo:
                tds = "".join(f"<td>{_inline_md(c)}</td>" for c in row)
                rows.append(f"<tr>{tds}</tr>")
            saida.append(
                '<div class="brief-tabela-wrap"><table><thead><tr>'
                + thead
                + "</tr></thead><tbody>"
                + "".join(rows)
                + "</tbody></table></div>"
            )
            continue

        if stripped == "---":
            fechar_lista()
            saida.append("<hr>")
            i += 1
            continue

        if stripped.startswith("#"):
            fechar_lista()
            nivel = len(stripped) - len(stripped.lstrip("#"))
            nivel = min(max(nivel, 1), 4)
            titulo = stripped[nivel:].strip()
            if nivel <= 2:
                fechar_alerta()
            if nivel == 2 and "PROIBI" in titulo.upper():
                saida.append('<div class="brief-alerta">')
                secao_alerta = True
            saida.append(f"<h{nivel}>{_inline_md(titulo)}</h{nivel}>")
            i += 1
            continue

        if stripped.startswith(">"):
            fechar_lista()
            citacao: list[str] = []
            while i < len(linhas) and linhas[i].strip().startswith(">"):
                citacao.append(re.sub(r"^>\s?", "", linhas[i].strip()))
                i += 1
            saida.append("<blockquote><p>" + _inline_md(" ".join(citacao)) + "</p></blockquote>")
            continue

        m_ul = re.match(r"^[-*]\s+(.*)$", stripped)
        m_ol = re.match(r"^(\d+)\.\s+(.*)$", stripped)
        if m_ul or m_ol:
            tipo = "ul" if m_ul else "ol"
            if lista != tipo:
                fechar_lista()
                saida.append(f"<{tipo}>")
                lista = tipo
            item = m_ul.group(1) if m_ul else m_ol.group(2)
            saida.append(f"<li>{_inline_md(item)}</li>")
            i += 1
            continue

        if not stripped:
            fechar_lista()
            i += 1
            continue

        fechar_lista()
        paragrafo = [stripped]
        i += 1
        while i < len(linhas):
            prox = linhas[i].strip()
            if (
                not prox
                or prox.startswith("#")
                or prox.startswith(">")
                or prox.startswith("|")
                or prox.startswith("```")
                or prox == "---"
                or re.match(r"^[-*]\s+", prox)
                or re.match(r"^\d+\.\s+", prox)
            ):
                break
            paragrafo.append(prox)
            i += 1
        saida.append("<p>" + _inline_md(" ".join(paragrafo)) + "</p>")

    fechar_lista()
    fechar_alerta()
    return "\n".join(saida)


def _legendas_txt(manifesto: dict) -> str:
    linhas = [
        "Promax Stream — Kit de Criativos & Anúncios",
        "Fichas de Meta Ads, legendas e passo a passo dos 20 anúncios",
        f"Gerado em: {manifesto.get('gerado_em', '')}",
        f"WhatsApp: {manifesto.get('whatsapp', '')}",
        "",
        "Antes de editar qualquer anúncio, leia o Brief Blindado (brief-promax-llm.md / .docx).",
        "Boas práticas: não citar marcas de terceiros; não usar os termos da seção PROIBIÇÕES do brief.",
        "",
    ]
    orient = manifesto.get("orientacoes_gerais") or {}
    if orient:
        linhas.append("Orientações gerais:")
        for chave, valor in orient.items():
            if isinstance(valor, dict):
                linhas.append(f"- {chave}:")
                for sub, subvalor in valor.items():
                    linhas.append(f"  - {sub}: {subvalor}")
            else:
                linhas.append(f"- {chave}: {valor}")
        linhas.append("")

    for item in manifesto.get("itens", []):
        tipo = item.get("tipo", "")
        linhas.append("=" * 56)
        linhas.append(f"{item.get('id', '')} · {item.get('titulo', '')}")
        linhas.append(f"Tipo: {tipo} · {item.get('subtipo', '')}")
        linhas.append(f"Etapa do funil: {item.get('etapa_funil', '')}")
        if item.get("angulo"):
            linhas.append(f"Ângulo: {item.get('angulo')}")
        linhas.append(f"Arquivo: {item.get('arquivo', '')}")
        linhas.append(f"Resolução: {item.get('resolucao', '')}")
        if item.get("duracao_s") is not None:
            linhas.append(f"Duração: {item['duracao_s']} s")
        linhas.append("")
        rotulo = "Fala / Roteiro" if tipo == "video" else "Copy da arte"
        linhas.append(f"{rotulo}:")
        linhas.append(item.get("copy_ou_fala") or "")
        linhas.append("")
        linhas.append("Texto Principal (Primary Text):")
        linhas.append(item.get("texto_principal") or "")
        linhas.append("")
        linhas.append(f"Título do anúncio (Headline): {item.get('titulo_anuncio') or ''}")
        linhas.append(f"Descrição (Description): {item.get('descricao_anuncio') or ''}")
        linhas.append(f"Botão CTA (Call to Action): {item.get('cta_meta') or item.get('cta') or ''}")
        linhas.append(f"Objetivo da campanha: {item.get('objetivo_campanha') or ''}")
        linhas.append(f"Posicionamento: {item.get('posicionamento') or ''}")
        linhas.append(f"Destino: {item.get('destino') or ''}")
        if item.get("mensagem_whatsapp"):
            linhas.append(f"Mensagem WhatsApp: {item.get('mensagem_whatsapp')}")
        linhas.append("")
        linhas.append("Legenda pronta:")
        linhas.append(item.get("legenda_post") or "")
        linhas.append("")
        linhas.append("Passo a passo:")
        for passo in item.get("passo_a_passo") or []:
            linhas.append(passo)
        linhas.append("")
    return "\n".join(linhas).rstrip() + "\n"


def _zip_criativos() -> bytes:
    manifesto = _manifesto()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as zf:
        for item in manifesto.get("itens", []):
            rel = item.get("arquivo")
            if not rel:
                continue
            caminho = (ADS / rel).resolve()
            if not str(caminho).startswith(str(ADS.resolve())) or not caminho.is_file():
                continue
            zf.write(caminho, arcname=rel)
        zf.writestr("legendas-e-roteiros.txt", _legendas_txt(manifesto).encode("utf-8"))
        if BRIEF_MD.is_file():
            zf.write(BRIEF_MD, arcname="brief-promax-llm.md")
        if BRIEF_DOCX.is_file():
            zf.write(BRIEF_DOCX, arcname="brief-promax-llm.docx")
    return buf.getvalue()


@app.middleware("http")
async def cabecalhos(request, call_next):
    resp = await call_next(request)
    resp.headers.setdefault("X-Robots-Tag", "noindex, nofollow")
    caminho = request.url.path
    if caminho.startswith("/static/") and resp.status_code in (200, 206):
        if caminho.endswith((".md", ".docx")) or caminho.endswith("/manifest.json"):
            resp.headers["Cache-Control"] = "no-cache"
        else:
            # CSS/JS levam ?v=VERSAO; imagens e vídeos do kit também podem ficar em cache.
            resp.headers["Cache-Control"] = "public, max-age=604800"
        if caminho.startswith("/static/ads/videos/"):
            resp.headers.setdefault("Accept-Ranges", "bytes")
            resp.headers.setdefault("Content-Type", "video/mp4")
    return resp


@app.get("/saude")
def saude():
    return {"ok": True, "versao": VERSAO}


def _pagina(nome: str, extra: dict | None = None) -> HTMLResponse:
    return HTMLResponse(_render(nome, extra), headers={"Cache-Control": "no-cache", **NOINDEX})


@app.api_route("/", methods=GET_HEAD, response_class=HTMLResponse)
def inicio():
    return _pagina("index.html")


@app.api_route("/ads", methods=GET_HEAD, response_class=HTMLResponse)
@app.api_route("/ads/", methods=GET_HEAD, response_class=HTMLResponse)
def ads():
    return _pagina("ads.html")


@app.api_route("/ads/brief", methods=GET_HEAD, response_class=HTMLResponse)
@app.api_route("/ads/brief/", methods=GET_HEAD, response_class=HTMLResponse)
def ads_brief():
    markdown = BRIEF_MD.read_text(encoding="utf-8") if BRIEF_MD.is_file() else ""
    return _pagina("ads-brief.html", {"BRIEF_HTML": _md_para_html(markdown)})


@app.api_route("/ads/baixar-tudo.zip", methods=GET_HEAD)
def ads_baixar_tudo():
    dados = _zip_criativos()
    return Response(
        dados,
        media_type="application/zip",
        headers={
            "Content-Disposition": 'attachment; filename="promax-stream-criativos.zip"',
            "Cache-Control": "no-cache",
            **NOINDEX,
        },
    )


@app.api_route("/privacidade", methods=GET_HEAD, response_class=HTMLResponse)
@app.api_route("/privacidade/", methods=GET_HEAD, response_class=HTMLResponse)
@app.api_route("/privacidade.html", methods=GET_HEAD, response_class=HTMLResponse)
def privacidade():
    return _pagina("privacidade.html")


@app.api_route("/termos", methods=GET_HEAD, response_class=HTMLResponse)
@app.api_route("/termos/", methods=GET_HEAD, response_class=HTMLResponse)
@app.api_route("/termos.html", methods=GET_HEAD, response_class=HTMLResponse)
def termos():
    return _pagina("termos.html")


@app.api_route("/cancelamento", methods=GET_HEAD, response_class=HTMLResponse)
@app.api_route("/cancelamento/", methods=GET_HEAD, response_class=HTMLResponse)
def cancelamento():
    return _pagina("cancelamento.html")


@app.api_route("/faq", methods=GET_HEAD, response_class=HTMLResponse)
@app.api_route("/faq/", methods=GET_HEAD, response_class=HTMLResponse)
def faq():
    return _pagina("faq.html")


def _redir_permanente(destino: str) -> RedirectResponse:
    return RedirectResponse(url=f"{BASE}{destino}", status_code=301, headers=NOINDEX)


@app.api_route("/perguntas-frequentes", methods=GET_HEAD)
@app.api_route("/perguntas-frequentes/", methods=GET_HEAD)
def perguntas_frequentes():
    return _redir_permanente("/faq")


@app.api_route("/cancelamento-e-reembolso", methods=GET_HEAD)
@app.api_route("/cancelamento-e-reembolso/", methods=GET_HEAD)
def cancelamento_e_reembolso():
    return _redir_permanente("/cancelamento")


@app.api_route("/robots.txt", methods=GET_HEAD, response_class=PlainTextResponse)
def robots():
    return PlainTextResponse("User-agent: *\nDisallow: /\n", headers=NOINDEX)


@app.api_route("/favicon.ico", methods=GET_HEAD)
def favicon():
    svg = (AQUI / "static" / "favicon.svg").read_bytes()
    return Response(svg, media_type="image/svg+xml", headers={"Cache-Control": "public, max-age=86400"})
