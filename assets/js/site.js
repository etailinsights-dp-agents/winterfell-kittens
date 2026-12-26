// The menu drawer, the menu's groups and the gallery buttons.
// Every page reads and links correctly without this file: the Menu link then
// jumps to the full menu in the footer, and a gallery scrolls by touch or keys.
(function () {
  "use strict";

  var root = document.documentElement;
  var button = document.querySelector("[data-menu-button]");
  var nav = document.querySelector("[data-site-nav]");
  var groups = nav ? Array.prototype.slice.call(nav.querySelectorAll("details")) : [];

  function closeGroups(except) {
    groups.forEach(function (group) {
      if (group !== except) { group.removeAttribute("open"); }
    });
  }

  if (button && nav) {
    var header = button.closest("header");

    var setOpen = function (open) {
      if (open) {
        // The drawer starts right under the header, wherever the header sits.
        header.scrollIntoView();
        root.style.setProperty("--menu-top", Math.max(0, header.getBoundingClientRect().bottom) + "px");
        root.setAttribute("data-menu", "open");
      } else {
        root.removeAttribute("data-menu");
        closeGroups(null);
      }
      button.setAttribute("aria-expanded", String(open));
      button.textContent = open ? "Close" : "Menu";
    };

    button.setAttribute("role", "button");
    button.setAttribute("aria-controls", nav.id);
    button.setAttribute("aria-expanded", "false");

    button.addEventListener("click", function (event) {
      event.preventDefault();
      setOpen(root.getAttribute("data-menu") !== "open");
    });

    // A link acts on Enter by itself. A button must act on the space bar too.
    button.addEventListener("keydown", function (event) {
      if (event.key === " ") {
        event.preventDefault();
        button.click();
      }
    });

    document.addEventListener("keydown", function (event) {
      if (event.key !== "Escape") { return; }
      var inGroup = document.activeElement && document.activeElement.closest("details");
      closeGroups(null);
      if (inGroup && nav.contains(inGroup)) { inGroup.querySelector("summary").focus(); }
      if (root.getAttribute("data-menu") === "open") {
        setOpen(false);
        button.focus();
      }
    });

    // Following a link inside the drawer closes it, so "back" shows the page and not the menu.
    nav.addEventListener("click", function (event) {
      if (event.target.closest("a")) { setOpen(false); }
    });

    // Wide screens show the menu in the header bar, so a drawer left open is closed.
    window.matchMedia("(min-width: 1200px)").addEventListener("change", function () { setOpen(false); });
  }

  // One group open at a time, and a click anywhere else closes it.
  groups.forEach(function (group) {
    group.addEventListener("toggle", function () {
      if (group.open) { closeGroups(group); }
    });
  });

  document.addEventListener("click", function (event) {
    if (root.getAttribute("data-menu") === "open") { return; }
    var inside = event.target.closest("details");
    closeGroups(inside && nav && nav.contains(inside) ? inside : null);
  });

  // Gallery buttons move the row by most of its width. The row also scrolls on its own.
  Array.prototype.forEach.call(document.querySelectorAll("[data-gallery]"), function (gallery) {
    var track = gallery.querySelector("[data-gallery-track]");
    if (!track) { return; }
    Array.prototype.forEach.call(gallery.querySelectorAll("[data-gallery-move]"), function (control) {
      control.hidden = false;
      control.addEventListener("click", function () {
        var direction = control.getAttribute("data-gallery-move") === "back" ? -1 : 1;
        track.scrollBy({ left: direction * track.clientWidth * 0.85, behavior: "smooth" });
      });
    });
  });
})();
