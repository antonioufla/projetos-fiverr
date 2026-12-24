"""Promax Stream: landing estatica de upsell, servida com o prefixo (ROOT_PATH) aplicado."""
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles

AQUI = Path(__file__).parent
VERSAO = os.getenv("VERSAO", "dev")
BASE = os.getenv("ROOT_PATH", "").rstrip("/")
GET_HEAD = ["GET", "HEAD"]
NOINDEX = {"X-Robots-Tag": "noindex, nofollow"}

app = FastAPI(title="Promax Stream", docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=AQUI / "static"), name="static")


def _render(nome: str) -> str:
    html = (AQUI / nome).read_text(encoding="utf-8")
    return html.replace("{{BASE}}", BASE).replace("{{VERSAO}}", VERSAO)


@app.middleware("http")
async def cabecalhos(request, call_next):
    resp = await call_next(request)
    resp.headers.setdefault("X-Robots-Tag", "noindex, nofollow")
    if request.url.path.startswith("/static/") and resp.status_code == 200:
        # CSS/JS levam ?v=VERSAO; imagens em /static/img/ tambem podem ficar em cache.
        resp.headers["Cache-Control"] = "public, max-age=604800"
    return resp


@app.get("/saude")
def saude():
    return {"ok": True, "versao": VERSAO}


def _pagina(nome: str) -> HTMLResponse:
    return HTMLResponse(_render(nome), headers={"Cache-Control": "no-cache", **NOINDEX})


@app.api_route("/", methods=GET_HEAD, response_class=HTMLResponse)
def inicio():
    return _pagina("index.html")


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
