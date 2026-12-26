// The menu drawer, the menu's groups, the gallery buttons, a kitten's age and the
// "show more" button of a long list.
// Every page reads and links correctly without this file: the Menu link then
// jumps to the full menu in the footer, a gallery scrolls by touch or keys, a
// kitten shows its birth date, and a long list is shown whole.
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

  // A kitten's age, counted today from its birth date, so that it is right every day.
  function plural(count, word) { return count + " " + word + (count === 1 ? "" : "s") + " old"; }

  function ageOn(born, today) {
    var days = Math.floor((Date.UTC(today[0], today[1], today[2]) - Date.UTC(born[0], born[1], born[2])) / 86400000);
    if (isNaN(days) || days < 1) { return ""; }
    if (days < 7) { return plural(days, "day"); }
    if (days < 16 * 7) { return plural(Math.floor(days / 7), "week"); }
    var months = (today[0] - born[0]) * 12 + (today[1] - born[1]) - (today[2] < born[2] ? 1 : 0);
    return months < 24 ? plural(months, "month") : plural(Math.floor(months / 12), "year");
  }

  var now = new Date();
  Array.prototype.forEach.call(document.querySelectorAll("[data-born]"), function (item) {
    var parts = item.getAttribute("data-born").split("-").map(Number);
    var age = ageOn([parts[0], parts[1] - 1, parts[2]], [now.getFullYear(), now.getMonth(), now.getDate()]);
    if (age) { item.textContent = ", " + age; }
  });

  // A long list of litters shows its first kittens, and the rest a step at a time.
  // The step is a number of kittens. A litter is never split.
  Array.prototype.forEach.call(document.querySelectorAll("[data-show-more]"), function (list) {
    var step = parseInt(list.getAttribute("data-show-more"), 10);
    var more = list.querySelector("[data-show-more-button]");
    var groups = Array.prototype.slice.call(list.querySelectorAll("[data-group]"));
    if (!more || !(step > 0)) { return; }

    // Shows hidden litters until enough kittens were added, or until +until+ is shown.
    var show = function (until) {
      var added = 0;
      var first = null;
      groups.forEach(function (group) {
        if (!group.hidden || (!until && added >= step) || (until && !until.closest("[hidden]"))) { return; }
        group.hidden = false;
        added += parseInt(group.getAttribute("data-count"), 10) || 1;
        first = first || group;
      });
      more.hidden = !groups.some(function (group) { return group.hidden; });
      return first;
    };

    var shown = 0;
    groups.forEach(function (group) {
      group.hidden = shown >= step;
      shown += parseInt(group.getAttribute("data-count"), 10) || 1;
    });
    more.hidden = !groups.some(function (group) { return group.hidden; });

    more.addEventListener("click", function () {
      var first = show(null);
      var heading = first && first.querySelector("h3");
      if (heading) { heading.focus(); }
    });

    // A link straight to a kitten further down opens the list as far as that kitten.
    var open = function () {
      var target = location.hash.length > 1 && document.getElementById(decodeURIComponent(location.hash.slice(1)));
      if (target && list.contains(target) && target.closest("[hidden]")) {
        show(target);
        target.scrollIntoView();
      }
    };
    open();
    window.addEventListener("hashchange", open);
  });
})();
