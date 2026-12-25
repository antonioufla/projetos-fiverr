(function () {
  var CONSENT_KEY = "promax_cookie_consent";
  var VIEW_CONTENT = {
    content_name: "Planos Promax Stream",
    content_category: "planos",
    currency: "BRL",
  };
  var viewContentEnviado = false;
  var viewContentPendente = false;

  function lerConsentimento() {
    try {
      return localStorage.getItem(CONSENT_KEY) || "";
    } catch (e) {
      return "";
    }
  }

  function gravarConsentimento(valor) {
    try {
      localStorage.setItem(CONSENT_KEY, valor);
    } catch (e) {}
  }

  function pixelId() {
    return (window.PROMAX_META_PIXEL_ID || "").trim();
  }

  function medicaoRecusada() {
    return lerConsentimento() === "denied" || window.PROMAX_META_PIXEL_DISABLED === true;
  }

  function carregarPixel() {
    var id = pixelId();
    if (!id || medicaoRecusada()) return;
    if (typeof window.fbq === "function") return;
    !(function (f, b, e, v, n, t, s) {
      if (f.fbq) return;
      n = f.fbq = function () {
        n.callMethod ? n.callMethod.apply(n, arguments) : n.queue.push(arguments);
      };
      if (!f._fbq) f._fbq = n;
      n.push = n;
      n.loaded = !0;
      n.version = "2.0";
      n.queue = [];
      t = b.createElement(e);
      t.async = !0;
      t.src = v;
      s = b.getElementsByTagName(e)[0];
      s.parentNode.insertBefore(t, s);
    })(window, document, "script", "https://connect.facebook.net/en_US/fbevents.js");
    window.fbq("init", id);
    window.fbq("track", "PageView", { content_name: window.location.pathname });
  }

  function rastrear(evento, params) {
    if (!pixelId() || medicaoRecusada()) return false;
    if (typeof window.fbq !== "function") carregarPixel();
    if (typeof window.fbq !== "function") return false;
    window.fbq("track", evento, params || {});
    return true;
  }

  function dispararViewContent() {
    if (viewContentEnviado) return true;
    if (!rastrear("ViewContent", VIEW_CONTENT)) {
      viewContentPendente = true;
      return false;
    }
    viewContentEnviado = true;
    viewContentPendente = false;
    return true;
  }

  function alvoViewContent() {
    var secao = document.getElementById("planos");
    if (!secao) return null;
    return secao.querySelector("h2") || secao;
  }

  function jaVisivel(el) {
    if (!el || !el.getBoundingClientRect) return false;
    var rect = el.getBoundingClientRect();
    var altura = window.innerHeight || document.documentElement.clientHeight || 0;
    return rect.bottom > 0 && rect.top < altura && rect.width >= 0 && rect.height >= 0;
  }

  function observarPlanos() {
    var alvo = alvoViewContent();
    if (!alvo) return;
    if (jaVisivel(alvo)) {
      dispararViewContent();
      return;
    }
    if (!("IntersectionObserver" in window)) {
      dispararViewContent();
      return;
    }
    var io = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting || entry.intersectionRatio > 0) {
            if (dispararViewContent()) io.disconnect();
          }
        });
      },
      { threshold: 0.01, rootMargin: "0px 0px -20% 0px" }
    );
    io.observe(alvo);
  }

  function caminhoFaq() {
    var path = (window.location.pathname || "").replace(/\/+$/, "") || "/";
    return path === "/faq" || path.slice(-4) === "/faq";
  }

  function listaContentIds(bruto) {
    var ids = (bruto || "").trim();
    if (!ids) return [];
    if (ids.charAt(0) === "[") {
      try {
        var parsed = JSON.parse(ids);
        if (Array.isArray(parsed)) {
          return parsed
            .map(function (item) {
              return String(item).trim();
            })
            .filter(Boolean);
        }
      } catch (e) {}
    }
    return ids
      .replace(/^\[|\]$/g, "")
      .split(",")
      .map(function (item) {
        return item.replace(/["'\s]/g, "");
      })
      .filter(Boolean);
  }

  function paramsDoBotao(el) {
    var evento = el.getAttribute("data-meta-event") || "";
    var local = el.getAttribute("data-button-location") || "";
    if (evento === "Lead") {
      return {
        evento: "Lead",
        params: {
          content_name: "Teste grátis 4 horas",
          content_category: "whatsapp_teste",
          button_location: local,
        },
      };
    }
    if (evento === "Contact") {
      return {
        evento: "Contact",
        params: {
          content_name: "Suporte WhatsApp",
          content_category: "whatsapp_suporte",
          button_location: local,
        },
      };
    }
    if (evento === "InitiateCheckout") {
      var lista = listaContentIds(el.getAttribute("data-content-ids") || "");
      var valor = parseFloat(el.getAttribute("data-value") || "");
      return {
        evento: "InitiateCheckout",
        params: {
          content_ids: lista,
          content_name: el.getAttribute("data-content-name") || "",
          value: valor,
          currency: el.getAttribute("data-currency") || "BRL",
          button_location: local,
        },
      };
    }
    return null;
  }

  function elementoDoEvento(ev) {
    var alvo = ev.target;
    if (!alvo) return null;
    if (alvo.nodeType !== 1) alvo = alvo.parentElement;
    if (!alvo || !alvo.closest) return null;
    return alvo.closest("[data-meta-event]");
  }

  function ligarCliques() {
    document.addEventListener(
      "click",
      function (ev) {
        var el = elementoDoEvento(ev);
        if (!el) return;
        var dados = paramsDoBotao(el);
        if (!dados) return;
        rastrear(dados.evento, dados.params);
      },
      true
    );
  }

  function banner() {
    return document.getElementById("cookie-banner");
  }

  function mostrarBanner() {
    var el = banner();
    if (!el) return;
    el.hidden = false;
    document.body.classList.add("cookie-banner-aberto");
  }

  function esconderBanner() {
    var el = banner();
    if (!el) return;
    el.hidden = true;
    document.body.classList.remove("cookie-banner-aberto");
  }

  function iniciarMedicao() {
    if (medicaoRecusada()) return;
    if (caminhoFaq()) dispararViewContent();
    else observarPlanos();
  }

  function aceitar() {
    gravarConsentimento("accepted");
    window.PROMAX_META_PIXEL_DISABLED = false;
    if (typeof window.fbq === "function") {
      try {
        window.fbq("consent", "grant");
      } catch (e) {}
    } else {
      carregarPixel();
    }
    esconderBanner();
    iniciarMedicao();
  }

  function recusar() {
    gravarConsentimento("denied");
    window.PROMAX_META_PIXEL_DISABLED = true;
    if (typeof window.fbq === "function") {
      try {
        window.fbq("consent", "revoke");
      } catch (e) {}
    }
    esconderBanner();
  }

  function ligarBanner() {
    var el = banner();
    if (!el) return;
    var aceitarBtn = el.querySelector("[data-cookie-accept]");
    var recusarBtn = el.querySelector("[data-cookie-deny]");
    if (aceitarBtn) aceitarBtn.addEventListener("click", aceitar);
    if (recusarBtn) recusarBtn.addEventListener("click", recusar);
    document.querySelectorAll("[data-cookie-prefs]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        mostrarBanner();
      });
    });
    if (!lerConsentimento()) mostrarBanner();
  }

  function iniciar() {
    ligarBanner();
    ligarCliques();
    iniciarMedicao();
    if (viewContentPendente) {
      var tentativas = 0;
      var timer = setInterval(function () {
        tentativas += 1;
        if (dispararViewContent() || tentativas >= 40) clearInterval(timer);
      }, 50);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
