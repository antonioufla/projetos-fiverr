(function () {
  var base = document.body.getAttribute("data-base") || "";
  var grade = document.getElementById("ads-grid");
  var vazio = document.getElementById("ads-vazio");
  var erro = document.getElementById("ads-erro");
  var contagem = document.getElementById("ads-contagem");
  var funilBox = document.getElementById("filtros-funil");
  var lightbox = document.getElementById("ads-lightbox");
  var lightboxImg = document.getElementById("ads-lightbox-img");
  var lightboxTitulo = document.getElementById("ads-lightbox-titulo");
  var lightboxBaixar = document.getElementById("ads-lightbox-baixar");
  var itens = [];
  var formato = "todos";
  var funil = "todos";

  function urlArquivo(rel) {
    return base + "/static/ads/" + rel;
  }

  function formatoDe(item) {
    if (item.tipo === "video") return "video";
    var sub = String(item.subtipo || "").toLowerCase();
    if (sub.indexOf("feed") !== -1) return "feed";
    return "stories";
  }

  function rotuloFormato(item) {
    var f = formatoDe(item);
    if (f === "video") return "Vídeo 9:16";
    if (f === "feed") return "Feed 4:5";
    return "Stories & Status 9:16";
  }

  function rotuloTipoVideo(item) {
    var sub = String(item.subtipo || "");
    if (/ugc/i.test(sub)) return "UGC";
    if (/narrado/i.test(sub)) return "Narrado";
    return sub || "Vídeo";
  }

  function duracao(item) {
    if (item.duracao_s == null) return "";
    var n = Number(item.duracao_s);
    if (!isFinite(n)) return "";
    return n.toLocaleString("pt-BR", { maximumFractionDigits: 1 }) + " s";
  }

  function nomeDownload(item) {
    var rel = String(item.arquivo || "");
    return rel.split("/").pop() || (item.id || "criativo");
  }

  function visiveis() {
    return itens.filter(function (item) {
      if (formato !== "todos" && formatoDe(item) !== formato) return false;
      if (funil !== "todos" && item.etapa_funil !== funil) return false;
      return true;
    });
  }

  function copiar(texto, botao) {
    var original = botao.getAttribute("data-label") || botao.textContent;
    function ok() {
      botao.textContent = "Copiado!";
      botao.classList.add("ads-copiado");
      setTimeout(function () {
        botao.textContent = original;
        botao.classList.remove("ads-copiado");
      }, 1800);
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(texto).then(ok).catch(fallback);
    } else {
      fallback();
    }
    function fallback() {
      var area = document.createElement("textarea");
      area.value = texto;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.left = "-9999px";
      document.body.appendChild(area);
      area.select();
      try { document.execCommand("copy"); ok(); } catch (e) {}
      document.body.removeChild(area);
    }
  }

  function abrirLightbox(item) {
    lightboxImg.src = urlArquivo(item.arquivo);
    lightboxImg.alt = item.titulo || "Criativo";
    lightboxTitulo.textContent = item.titulo || "";
    lightboxBaixar.href = urlArquivo(item.arquivo);
    lightboxBaixar.setAttribute("download", nomeDownload(item));
    lightbox.hidden = false;
    document.body.style.overflow = "hidden";
    lightbox.querySelector(".ads-lightbox-fechar").focus();
  }

  function fecharLightbox() {
    lightbox.hidden = true;
    lightboxImg.removeAttribute("src");
    document.body.style.overflow = "";
  }

  function selo(texto, classe) {
    var el = document.createElement("span");
    el.className = "ads-selo " + classe;
    el.textContent = texto;
    return el;
  }

  function bloco(titulo, texto) {
    var wrap = document.createElement("div");
    wrap.className = "ads-bloco";
    var h = document.createElement("h3");
    h.textContent = titulo;
    var p = document.createElement("p");
    p.textContent = texto || "";
    wrap.appendChild(h);
    wrap.appendChild(p);
    return wrap;
  }

  function botaoCopiar(texto) {
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "btn bo";
    btn.textContent = "Copiar legenda";
    btn.setAttribute("data-label", "Copiar legenda");
    btn.addEventListener("click", function () { copiar(texto || "", btn); });
    return btn;
  }

  function botaoBaixar(item, rotulo) {
    var a = document.createElement("a");
    a.className = "btn bp";
    a.href = urlArquivo(item.arquivo);
    a.setAttribute("download", nomeDownload(item));
    a.textContent = rotulo;
    return a;
  }

  function cardVideo(item) {
    var card = document.createElement("article");
    card.className = "ads-card video";
    var media = document.createElement("div");
    media.className = "ads-media video";
    var video = document.createElement("video");
    video.controls = true;
    video.playsInline = true;
    video.setAttribute("playsinline", "");
    video.setAttribute("preload", "metadata");
    video.setAttribute("controlslist", "nodownload");
    var source = document.createElement("source");
    source.src = urlArquivo(item.arquivo);
    source.type = "video/mp4";
    video.appendChild(source);
    media.appendChild(video);

    var body = document.createElement("div");
    body.className = "ads-body";
    var selos = document.createElement("div");
    selos.className = "ads-selos";
    selos.appendChild(selo(rotuloTipoVideo(item), "tipo"));
    selos.appendChild(selo(item.etapa_funil || "", "funil"));
    if (duracao(item)) selos.appendChild(selo(duracao(item), "duracao"));
    var titulo = document.createElement("h2");
    titulo.textContent = item.titulo || item.id;
    var acoes = document.createElement("div");
    acoes.className = "ads-acoes";
    acoes.appendChild(botaoCopiar(item.legenda_post));
    acoes.appendChild(botaoBaixar(item, "Baixar MP4"));
    body.appendChild(selos);
    body.appendChild(titulo);
    body.appendChild(bloco("Fala / Roteiro", item.copy_ou_fala));
    body.appendChild(bloco("Legenda pronta", item.legenda_post));
    body.appendChild(acoes);
    card.appendChild(media);
    card.appendChild(body);
    return card;
  }

  function cardImagem(item) {
    var card = document.createElement("article");
    card.className = "ads-card imagem";
    var media = document.createElement("button");
    media.type = "button";
    media.className = "ads-media " + formatoDe(item);
    media.setAttribute("aria-label", "Ampliar " + (item.titulo || "imagem"));
    var img = document.createElement("img");
    img.src = urlArquivo(item.arquivo);
    img.alt = item.titulo || "Criativo";
    img.loading = "lazy";
    if (item.resolucao) {
      var partes = String(item.resolucao).split("x");
      if (partes.length === 2) {
        img.width = Number(partes[0]) || 1080;
        img.height = Number(partes[1]) || 1350;
      }
    }
    media.appendChild(img);
    media.addEventListener("click", function () { abrirLightbox(item); });

    var body = document.createElement("div");
    body.className = "ads-body";
    var selos = document.createElement("div");
    selos.className = "ads-selos";
    selos.appendChild(selo(rotuloFormato(item), "tipo"));
    selos.appendChild(selo(item.etapa_funil || "", "funil"));
    var titulo = document.createElement("h2");
    titulo.textContent = item.titulo || item.id;
    var acoes = document.createElement("div");
    acoes.className = "ads-acoes";
    acoes.appendChild(botaoCopiar(item.legenda_post));
    acoes.appendChild(botaoBaixar(item, "Baixar JPG"));
    body.appendChild(selos);
    body.appendChild(titulo);
    body.appendChild(bloco("Legenda pronta", item.legenda_post));
    body.appendChild(acoes);
    card.appendChild(media);
    card.appendChild(body);
    return card;
  }

  function render() {
    var lista = visiveis();
    grade.innerHTML = "";
    lista.forEach(function (item) {
      grade.appendChild(item.tipo === "video" ? cardVideo(item) : cardImagem(item));
    });
    vazio.hidden = lista.length !== 0;
    var n = lista.length;
    contagem.textContent = n === 1 ? "1 criativo neste filtro" : n + " criativos neste filtro";
  }

  function marcar(grupo, attr, valor) {
    grupo.querySelectorAll(".ads-chip").forEach(function (btn) {
      var on = btn.getAttribute(attr) === valor;
      btn.classList.toggle("is-on", on);
      btn.setAttribute("aria-selected", on ? "true" : "false");
    });
  }

  document.getElementById("filtros-formato").addEventListener("click", function (ev) {
    var btn = ev.target.closest("[data-formato]");
    if (!btn) return;
    formato = btn.getAttribute("data-formato");
    marcar(document.getElementById("filtros-formato"), "data-formato", formato);
    render();
  });

  funilBox.addEventListener("click", function (ev) {
    var btn = ev.target.closest("[data-funil]");
    if (!btn) return;
    funil = btn.getAttribute("data-funil");
    marcar(funilBox, "data-funil", funil);
    render();
  });

  lightbox.addEventListener("click", function (ev) {
    if (ev.target.hasAttribute("data-fechar")) fecharLightbox();
  });
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape" && !lightbox.hidden) fecharLightbox();
  });

  fetch(base + "/static/ads/manifest.json")
    .then(function (resp) {
      if (!resp.ok) throw new Error("manifest");
      return resp.json();
    })
    .then(function (dados) {
      itens = Array.isArray(dados.itens) ? dados.itens : [];
      var etapas = [];
      itens.forEach(function (item) {
        if (item.etapa_funil && etapas.indexOf(item.etapa_funil) === -1) etapas.push(item.etapa_funil);
      });
      etapas.forEach(function (etapa) {
        var btn = document.createElement("button");
        btn.type = "button";
        btn.className = "ads-chip";
        btn.setAttribute("data-funil", etapa);
        btn.setAttribute("role", "tab");
        btn.setAttribute("aria-selected", "false");
        var qtd = itens.filter(function (item) { return item.etapa_funil === etapa; }).length;
        btn.textContent = etapa + " (" + qtd + ")";
        funilBox.appendChild(btn);
      });
      erro.hidden = true;
      render();
    })
    .catch(function () {
      erro.hidden = false;
      contagem.textContent = "";
    });
})();
