// Widget demo page helpers (kept out of the HTML: the site's Content-Security-Policy blocks inline scripts).
(function () {
  "use strict";
  var tag = document.getElementById("embed-tag");
  // Show the tag for the site this page is served from, so the copied line always matches the live host.
  if (tag && /^https:/.test(location.origin)) {
    tag.textContent = '<script src="' + location.origin + '/widget.js" defer></script>';
  }
  var button = document.getElementById("open-chat");
  if (button) {
    button.addEventListener("click", function () {
      if (window.SRUBuddy) window.SRUBuddy.open();
    });
  }
})();
