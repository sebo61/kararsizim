// Oy formunu fetch ile gönderir ve sonuçları animasyonlu gösterir.
// JS yoksa form normal POST olarak çalışır (sunucu yönlendirir).
(function () {
  "use strict";

  var form = document.querySelector("[data-vote-form]");
  if (!form) return;

  var resultsBox = document.querySelector("[data-results]");
  var totalEl = document.querySelector("[data-total]");
  var errorEl = form.querySelector("[data-vote-error]");
  var csrfToken = form.querySelector("[name=csrfmiddlewaretoken]").value;
  var percentFormat = new Intl.NumberFormat("tr-TR", { maximumFractionDigits: 1 });

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function renderResults(data) {
    var list = el("ul", "results");
    var bars = [];
    data.results.forEach(function (r, index) {
      var mine = r.id === data.voted_choice_id;
      var item = el("li", "result color-" + (index + 1) + (mine ? " result--mine" : ""));
      var head = el("div", "result__head");
      var text = el("span", "result__text", r.text);
      if (mine) {
        text.appendChild(document.createTextNode(" "));
        text.appendChild(el("span", "result__mine", "✓ Senin seçimin"));
      }
      head.appendChild(text);
      head.appendChild(el("span", "result__nums", "%" + percentFormat.format(r.percent) + " · " + r.votes + " oy"));
      var track = el("div", "result__track");
      var bar = el("div", "result__bar");
      bar.style.width = "0%";
      track.appendChild(bar);
      item.appendChild(head);
      item.appendChild(track);
      list.appendChild(item);
      bars.push([bar, r.percent]);
    });
    resultsBox.replaceChildren(list);
    resultsBox.hidden = false;
    totalEl.textContent = data.total;
    // "Sonuçlar oy verince görünür" notunu kaldır.
    totalEl.parentNode.replaceChildren(totalEl, document.createTextNode(" oy"));
    // Çubukların 0'dan dolması için bir kare bekle.
    requestAnimationFrame(function () {
      requestAnimationFrame(function () {
        bars.forEach(function (pair) { pair[0].style.width = pair[1] + "%"; });
      });
    });
  }

  function showError(message) {
    errorEl.textContent = message;
    errorEl.hidden = false;
  }

  form.addEventListener("submit", function (event) {
    var button = event.submitter;
    if (!button || button.name !== "choice") return;
    event.preventDefault();

    var buttons = form.querySelectorAll("button");
    buttons.forEach(function (b) { b.disabled = true; });
    errorEl.hidden = true;

    var body = new FormData(form);
    body.append("choice", button.value);

    fetch(form.action, {
      method: "POST",
      body: body,
      credentials: "same-origin",
      headers: { "X-CSRFToken": csrfToken, "Accept": "application/json" },
    })
      .then(function (response) {
        return response.json().catch(function () { return { ok: false }; });
      })
      .then(function (data) {
        if (data.ok) {
          renderResults(data);
          form.remove();
          // Basılan düğme kalktı; klavye odağını sonuçlara taşı.
          resultsBox.focus();
          return;
        }
        showError(data.error || "Oy kaydedilemedi. Sayfayı yenileyip tekrar dene.");
        buttons.forEach(function (b) { b.disabled = false; });
      })
      .catch(function () {
        showError("Bağlantı hatası. Tekrar dene.");
        buttons.forEach(function (b) { b.disabled = false; });
      });
  });
})();
