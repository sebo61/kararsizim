// Anket oluşturma formu: seçenek satırı ekleme/kaldırma.
// JS kapalıyken sunucu 5 alan çizer, boş olanlar yok sayılır.
(function () {
  "use strict";

  var fieldset = document.querySelector(".choices[data-min][data-max]");
  if (!fieldset) return;

  var list = fieldset.querySelector("[data-choice-list]");
  var addButton = fieldset.querySelector("[data-choice-add]");
  var min = parseInt(fieldset.dataset.min, 10);
  var max = parseInt(fieldset.dataset.max, 10);

  function rows() {
    return Array.prototype.slice.call(list.querySelectorAll("[data-choice-row]"));
  }

  function isEmpty(row) {
    return row.querySelector("[data-choice-input]").value.trim() === "";
  }

  // Yeni satırlar için boş bir şablon.
  var blankRow = rows()[0].cloneNode(true);
  blankRow.querySelector("[data-choice-input]").value = "";
  blankRow.querySelector("[data-choice-input]").removeAttribute("value");

  function refresh() {
    var all = rows();
    all.forEach(function (row, index) {
      var n = index + 1;
      var input = row.querySelector("[data-choice-input]");
      var label = row.querySelector("[data-choice-label]");
      var remove = row.querySelector("[data-choice-remove]");
      input.id = "choice_" + n;
      input.placeholder = "Seçenek " + n;
      label.htmlFor = input.id;
      label.textContent = "Seçenek " + n;
      remove.setAttribute("aria-label", "Seçenek " + n + "'i kaldır");
      remove.hidden = false;
      remove.disabled = all.length <= min;
    });
    addButton.hidden = false;
    addButton.disabled = all.length >= max;
  }

  // Başlangıçta fazladan boş satırları kaldır: en az `min`, en az dolu satır sayısı kadar kalsın.
  var filled = rows().filter(function (row) { return !isEmpty(row); }).length;
  var keep = Math.max(min, filled);
  rows().reverse().forEach(function (row) {
    if (rows().length > keep && isEmpty(row)) row.remove();
  });

  addButton.addEventListener("click", function () {
    if (rows().length >= max) return;
    var row = blankRow.cloneNode(true);
    list.appendChild(row);
    refresh();
    row.querySelector("[data-choice-input]").focus();
  });

  list.addEventListener("click", function (event) {
    var button = event.target.closest("[data-choice-remove]");
    if (!button || rows().length <= min) return;
    var row = button.closest("[data-choice-row]");
    var next = row.nextElementSibling || row.previousElementSibling;
    row.remove();
    refresh();
    if (next) next.querySelector("[data-choice-input]").focus();
  });

  refresh();
})();
