"""Injeta Pixel da Meta, aviso de cookies e scripts só nas páginas públicas."""
from __future__ import annotations

import html
import os
import re

PAGINAS_PUBLICAS = frozenset(
    {
        "index.html",
        "faq.html",
        "termos.html",
        "privacidade.html",
        "cancelamento.html",
    }
)

CONSENT_KEY = "promax_cookie_consent"


def pixel_id() -> str:
    bruto = (os.getenv("META_PIXEL_ID") or "").strip()
    return bruto if re.fullmatch(r"\d{5,20}", bruto) else ""


def snippet_pixel(pid: str) -> str:
    if not pid:
        return ""
    pid_html = html.escape(pid, quote=True)
    return f"""<!-- Meta Pixel Code -->
<script>
(function () {{
  var PIXEL_ID = "{pid_html}";
  window.PROMAX_META_PIXEL_ID = PIXEL_ID;
  function recusou() {{
    try {{ return localStorage.getItem("{CONSENT_KEY}") === "denied"; }} catch (e) {{ return false; }}
  }}
  if (recusou()) {{
    window.PROMAX_META_PIXEL_DISABLED = true;
    return;
  }}
  !function(f,b,e,v,n,t,s)
  {{if(f.fbq)return;n=f.fbq=function(){{n.callMethod?
  n.callMethod.apply(n,arguments):n.queue.push(arguments)}};
  if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version='2.0';
  n.queue=[];t=b.createElement(e);t.async=!0;
  t.src=v;s=b.getElementsByTagName(e)[0];
  s.parentNode.insertBefore(t,s)}}(window, document,'script',
  'https://connect.facebook.net/en_US/fbevents.js');
  fbq('init', PIXEL_ID);
  fbq('track', 'PageView', {{ content_name: window.location.pathname }});
}})();
</script>
<noscript><img height="1" width="1" style="display:none"
src="https://www.facebook.com/tr?id={pid_html}&ev=PageView&noscript=1"
alt="" /></noscript>
<!-- End Meta Pixel Code -->
"""


def banner_html(base: str) -> str:
    priv = html.escape((base or "") + "/privacidade", quote=True)
    return f"""<div class="cookie-banner" id="cookie-banner" hidden role="dialog" aria-labelledby="cookie-banner-titulo" aria-describedby="cookie-banner-texto">
  <div class="wrap cookie-banner-inner">
    <p id="cookie-banner-titulo"><strong>Cookies e medição</strong></p>
    <p id="cookie-banner-texto">Usamos cookies e o Pixel da Meta para medir visitas, otimizar campanhas e fazer remarketing. Você pode aceitar ou recusar a medição. Saiba mais na <a href="{priv}">Política de Privacidade</a>.</p>
    <div class="cookie-banner-actions">
      <button type="button" class="btn bp btn-sm" data-cookie-accept>Aceitar</button>
      <button type="button" class="btn bo btn-sm" data-cookie-deny>Recusar medição</button>
    </div>
  </div>
</div>
"""


def injetar_pagina_publica(html_pagina: str, nome: str, base: str, versao: str) -> str:
    if nome not in PAGINAS_PUBLICAS:
        return html_pagina

    pid = pixel_id()
    snippet = snippet_pixel(pid)
    if snippet and "</head>" in html_pagina:
        html_pagina = html_pagina.replace("</head>", snippet + "</head>", 1)

    marca_faq = f'<a href="{base}/faq">Perguntas frequentes</a>'
    botao_prefs = (
        marca_faq
        + '\n        <button type="button" class="cookie-prefs" data-cookie-prefs>'
        + "Preferências de cookies</button>"
    )
    if marca_faq in html_pagina and "data-cookie-prefs" not in html_pagina:
        html_pagina = html_pagina.replace(marca_faq, botao_prefs, 1)

    extras = banner_html(base)
    extras += f'<script src="{html.escape(base, quote=True)}/static/meta-pixel.js?v={html.escape(versao, quote=True)}" defer></script>\n'
    if "</body>" in html_pagina:
        html_pagina = html_pagina.replace("</body>", extras + "</body>", 1)
    return html_pagina
