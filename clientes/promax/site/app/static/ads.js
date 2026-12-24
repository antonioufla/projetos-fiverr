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
    var url = base + "/static/ads/" + rel;
    // Versão pelo tamanho do arquivo: quando a peça é trocada, o navegador/CDN busca o arquivo novo.
    var item = itens.find(function (it) { return it.arquivo === rel; });
    if (item && item.tamanho_kb != null) url += "?v=" + encodeURIComponent(String(item.tamanho_kb));
    return url;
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

  function copiarBrief(botao) {
    fetch(base + "/static/ads/brief-promax-llm.md")
      .then(function (resp) {
        if (!resp.ok) throw new Error("brief");
        return resp.text();
      })
      .then(function (texto) { copiar(texto, botao); })
      .catch(function () {
        botao.textContent = "Não foi possível copiar";
        setTimeout(function () {
          botao.textContent = botao.getAttribute("data-label") || "Copiar Brief para LLM";
        }, 1800);
      });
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

  function bloco(titulo, texto, classe) {
    var wrap = document.createElement("div");
    wrap.className = "ads-bloco" + (classe ? " " + classe : "");
    var h = document.createElement("h3");
    h.textContent = titulo;
    var p = document.createElement("p");
    p.textContent = texto || "";
    wrap.appendChild(h);
    wrap.appendChild(p);
    return wrap;
  }

  function botaoCopiar(texto, rotulo) {
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "btn bo";
    btn.textContent = rotulo;
    btn.setAttribute("data-label", rotulo);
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

  function fichaCompleta(item) {
    var linhas = [
      "ID: " + (item.id || ""),
      "Peça: " + (item.titulo || ""),
      "Formato: " + (item.subtipo || ""),
      "Etapa do funil: " + (item.etapa_funil || ""),
      "Ângulo: " + (item.angulo || ""),
      "",
      "Texto Principal (Primary Text):",
      item.texto_principal || "",
      "",
      "Título do anúncio (Headline): " + (item.titulo_anuncio || ""),
      "Descrição (Description): " + (item.descricao_anuncio || ""),
      "Botão CTA (Call to Action): " + (item.cta_meta || item.cta || ""),
      "Objetivo da campanha: " + (item.objetivo_campanha || ""),
      "Posicionamento: " + (item.posicionamento || ""),
      "Destino: " + (item.destino || "")
    ];
    if (item.mensagem_whatsapp) {
      linhas.push("Mensagem WhatsApp: " + item.mensagem_whatsapp);
    }
    linhas.push("");
    linhas.push("Passo a passo:");
    (item.passo_a_passo || []).forEach(function (passo) {
      linhas.push(passo);
    });
    return linhas.join("\n");
  }

  function blocoDestino(item) {
    var wrap = document.createElement("div");
    wrap.className = "ads-bloco ads-destino";
    var h = document.createElement("h3");
    h.textContent = "Objetivo, posicionamento e destino";
    wrap.appendChild(h);

    var objetivo = document.createElement("p");
    objetivo.innerHTML = "";
    objetivo.textContent = (item.objetivo_campanha || "") + " · " + (item.posicionamento || "");
    wrap.appendChild(objetivo);

    var destino = document.createElement("p");
    destino.className = "ads-destino-url";
    var link = document.createElement("a");
    link.href = item.destino || "#";
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = item.destino || "";
    destino.appendChild(document.createTextNode("Destino: "));
    destino.appendChild(link);
    wrap.appendChild(destino);

    if (item.mensagem_whatsapp) {
      var msg = document.createElement("p");
      msg.className = "ads-whatsapp-msg";
      msg.textContent = "Mensagem pré-preenchida: " + item.mensagem_whatsapp;
      wrap.appendChild(msg);
    }
    return wrap;
  }

  function blocoPassos(item) {
    var det = document.createElement("details");
    det.className = "ads-passos";
    det.open = true;
    var sum = document.createElement("summary");
    sum.textContent = "Ver passo a passo da peça";
    det.appendChild(sum);
    var ol = document.createElement("ol");
    (item.passo_a_passo || []).forEach(function (passo) {
      var li = document.createElement("li");
      li.textContent = String(passo || "").replace(/^\d+\.\s*/, "");
      ol.appendChild(li);
    });
    det.appendChild(ol);
    return det;
  }

  function blocoMeta(item) {
    var wrap = document.createElement("div");
    wrap.className = "ads-meta-copy";
    wrap.appendChild(bloco("Título do anúncio (Headline)", item.titulo_anuncio));
    wrap.appendChild(bloco("Descrição (Description)", item.descricao_anuncio));
    var cta = document.createElement("p");
    cta.className = "ads-cta-meta";
    cta.textContent = "Botão CTA: " + (item.cta_meta || item.cta || "");
    wrap.appendChild(cta);
    return wrap;
  }

  function preencherCorpo(body, item, rotuloBaixar) {
    var selos = document.createElement("div");
    selos.className = "ads-selos";
    selos.appendChild(selo(item.id || "", "id"));
    if (item.tipo === "video") selos.appendChild(selo(rotuloTipoVideo(item), "tipo"));
    else selos.appendChild(selo(rotuloFormato(item), "tipo"));
    selos.appendChild(selo(item.etapa_funil || "", "funil"));
    if (duracao(item)) selos.appendChild(selo(duracao(item), "duracao"));

    var titulo = document.createElement("h2");
    titulo.textContent = item.titulo || item.id;

    var principal = bloco("Texto principal (Primary Text)", item.texto_principal, "ads-principal");
    var copiarPrincipal = botaoCopiar(item.texto_principal, "Copiar texto principal");
    principal.appendChild(copiarPrincipal);

    var acoes = document.createElement("div");
    acoes.className = "ads-acoes";
    acoes.appendChild(botaoCopiar(fichaCompleta(item), "Copiar ficha completa deste anúncio (para LLM / Meta Ads)"));
    acoes.appendChild(botaoBaixar(item, rotuloBaixar));

    body.appendChild(selos);
    body.appendChild(titulo);
    if (item.angulo) {
      var angulo = document.createElement("p");
      angulo.className = "ads-angulo";
      angulo.textContent = "Ângulo: " + item.angulo;
      body.appendChild(angulo);
    }
    if (item.tipo === "video") body.appendChild(bloco("Fala / Roteiro", item.copy_ou_fala));
    else body.appendChild(bloco("Copy da arte", item.copy_ou_fala));
    body.appendChild(principal);
    body.appendChild(blocoMeta(item));
    body.appendChild(blocoDestino(item));
    body.appendChild(blocoPassos(item));
    body.appendChild(acoes);
  }

  function cardVideo(item) {
    var card = document.createElement("article");
    card.className = "ads-card video";
    card.id = String(item.id || "").toLowerCase();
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
    preencherCorpo(body, item, "Baixar MP4");
    card.appendChild(media);
    card.appendChild(body);
    return card;
  }

  function cardImagem(item) {
    var card = document.createElement("article");
    card.className = "ads-card imagem";
    card.id = String(item.id || "").toLowerCase();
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
    preencherCorpo(body, item, "Baixar JPG");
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

  var copiarBriefBtn = document.getElementById("copiar-brief");
  if (copiarBriefBtn) {
    copiarBriefBtn.addEventListener("click", function () { copiarBrief(copiarBriefBtn); });
  }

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
