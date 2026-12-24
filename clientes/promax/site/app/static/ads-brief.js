(function () {
  var base = document.body.getAttribute("data-base") || "";
  var botao = document.getElementById("copiar-brief-completo");
  if (!botao) return;

  function copiar(texto) {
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

  botao.addEventListener("click", function () {
    fetch(base + "/static/ads/brief-promax-llm.md")
      .then(function (resp) {
        if (!resp.ok) throw new Error("brief");
        return resp.text();
      })
      .then(copiar)
      .catch(function () {
        botao.textContent = "Não foi possível copiar";
        setTimeout(function () {
          botao.textContent = botao.getAttribute("data-label") || "Copiar Brief completo para LLM";
        }, 1800);
      });
  });
})();
