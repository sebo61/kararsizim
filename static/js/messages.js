// Mesaj kutularına kapatma düğmesi ekler. JS yoksa kutular sadece görünür kalır.
(function () {
  "use strict";

  document.querySelectorAll("[data-message-close]").forEach(function (button) {
    button.hidden = false;
    button.addEventListener("click", function () {
      var box = button.closest(".message");
      var list = box.parentNode;
      box.remove();
      // Klavye odağı kaybolmasın: sıradaki mesaja, yoksa içeriğe geç.
      var next = list.querySelector("[data-message-close]");
      if (next) {
        next.focus();
      } else {
        list.remove();
        document.getElementById("icerik").focus();
      }
    });
  });
})();
