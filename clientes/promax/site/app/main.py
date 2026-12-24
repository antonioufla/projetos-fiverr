"""Promax Stream: landing estatica de upsell, servida com o prefixo (ROOT_PATH) aplicado."""
import io
import json
import mimetypes
import os
import zipfile
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles

AQUI = Path(__file__).parent
ADS = AQUI / "static" / "ads"
VERSAO = os.getenv("VERSAO", "dev")
BASE = os.getenv("ROOT_PATH", "").rstrip("/")
GET_HEAD = ["GET", "HEAD"]
NOINDEX = {"X-Robots-Tag": "noindex, nofollow"}

mimetypes.add_type("video/mp4", ".mp4")
mimetypes.add_type("image/jpeg", ".jpg")
mimetypes.add_type("image/jpeg", ".jpeg")

app = FastAPI(title="Promax Stream", docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=AQUI / "static"), name="static")


def _render(nome: str) -> str:
    html = (AQUI / nome).read_text(encoding="utf-8")
    return html.replace("{{BASE}}", BASE).replace("{{VERSAO}}", VERSAO)


def _manifesto() -> dict:
    return json.loads((ADS / "manifest.json").read_text(encoding="utf-8"))


def _legendas_txt(manifesto: dict) -> str:
    linhas = [
        "Promax Stream — Kit de Criativos & Anúncios",
        "Legendas prontas e roteiros para o time de marketing",
        f"Gerado em: {manifesto.get('gerado_em', '')}",
        f"WhatsApp: {manifesto.get('whatsapp', '')}",
        "",
        "Boas práticas: não citar marcas de streaming terceiras; não usar os termos IPTV, P2P ou M3U.",
        "",
    ]
    for item in manifesto.get("itens", []):
        tipo = item.get("tipo", "")
        linhas.append("=" * 56)
        linhas.append(f"{item.get('id', '')} · {item.get('titulo', '')}")
        linhas.append(f"Tipo: {tipo} · {item.get('subtipo', '')}")
        linhas.append(f"Etapa do funil: {item.get('etapa_funil', '')}")
        linhas.append(f"Arquivo: {item.get('arquivo', '')}")
        linhas.append(f"Resolução: {item.get('resolucao', '')}")
        if item.get("duracao_s") is not None:
            linhas.append(f"Duração: {item['duracao_s']} s")
        linhas.append("")
        rotulo = "Fala / Roteiro" if tipo == "video" else "Copy da arte"
        linhas.append(f"{rotulo}:")
        linhas.append(item.get("copy_ou_fala") or "")
        linhas.append("")
        linhas.append("Legenda pronta:")
        linhas.append(item.get("legenda_post") or "")
        linhas.append("")
        linhas.append(f"CTA: {item.get('cta') or ''}")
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
    return buf.getvalue()


@app.middleware("http")
async def cabecalhos(request, call_next):
    resp = await call_next(request)
    resp.headers.setdefault("X-Robots-Tag", "noindex, nofollow")
    caminho = request.url.path
    if caminho.startswith("/static/") and resp.status_code in (200, 206):
        # CSS/JS levam ?v=VERSAO; imagens e vídeos do kit também podem ficar em cache.
        resp.headers["Cache-Control"] = "public, max-age=604800"
        if caminho.startswith("/static/ads/videos/"):
            resp.headers.setdefault("Accept-Ranges", "bytes")
            resp.headers.setdefault("Content-Type", "video/mp4")
    return resp


@app.get("/saude")
def saude():
    return {"ok": True, "versao": VERSAO}


def _pagina(nome: str) -> HTMLResponse:
    return HTMLResponse(_render(nome), headers={"Cache-Control": "no-cache", **NOINDEX})


@app.api_route("/", methods=GET_HEAD, response_class=HTMLResponse)
def inicio():
    return _pagina("index.html")


@app.api_route("/ads", methods=GET_HEAD, response_class=HTMLResponse)
@app.api_route("/ads/", methods=GET_HEAD, response_class=HTMLResponse)
def ads():
    return _pagina("ads.html")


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
@app.api_route("/privacidade.html", methods=GET_HEAD, response_class=HTMLResponse)
def privacidade():
    return _pagina("privacidade.html")


@app.api_route("/termos", methods=GET_HEAD, response_class=HTMLResponse)
@app.api_route("/termos.html", methods=GET_HEAD, response_class=HTMLResponse)
def termos():
    return _pagina("termos.html")


@app.api_route("/robots.txt", methods=GET_HEAD, response_class=PlainTextResponse)
def robots():
    return PlainTextResponse("User-agent: *\nDisallow: /\n", headers=NOINDEX)


@app.api_route("/favicon.ico", methods=GET_HEAD)
def favicon():
    svg = (AQUI / "static" / "favicon.svg").read_bytes()
    return Response(svg, media_type="image/svg+xml", headers={"Cache-Control": "public, max-age=86400"})
