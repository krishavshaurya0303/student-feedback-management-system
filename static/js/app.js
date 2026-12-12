/*
  app.js - Small interface helpers used on every page.
  Plain JavaScript, no libraries.

  1. Light / dark theme switch
  2. Toast notifications (flash messages)
  3. "Are you sure?" dialog before deleting
  4. Live table search, department filter and column sorting
  5. Animated counting numbers
  6. Mobile sidebar
  7. Ctrl+K command palette
  8. Misc: auto-submit selects, print buttons, show password
*/
(function () {
  "use strict";

  /* ---------- 1. Theme ---------- */
  document.querySelectorAll("[data-theme-toggle]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var root = document.documentElement;
      var next = root.getAttribute("data-theme") === "light" ? "dark" : "light";
      root.setAttribute("data-theme", next);
      localStorage.setItem("theme", next);
      document.dispatchEvent(new Event("themechange"));   // charts redraw their colours
    });
  });

  /* ---------- 2. Toasts ---------- */
  document.querySelectorAll(".toast").forEach(function (toast, i) {
    function hide() {
      toast.classList.add("leaving");
      setTimeout(function () { toast.remove(); }, 300);
    }
    toast.querySelector(".toast-close").addEventListener("click", hide);
    setTimeout(hide, 5000 + i * 600);
  });

  /* ---------- 3. Confirm before delete ---------- */
  var modal = document.getElementById("confirm-modal");
  var pendingForm = null;
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (form.dataset.confirmed) return;           // already confirmed -> really submit
      event.preventDefault();
      pendingForm = form;
      modal.querySelector(".modal-text").textContent = form.dataset.confirm;
      modal.hidden = false;
      modal.querySelector("[data-modal-cancel]").focus();
    });
  });
  if (modal) {
    modal.querySelector("[data-modal-cancel]").addEventListener("click", function () {
      modal.hidden = true; pendingForm = null;
    });
    modal.querySelector("[data-modal-confirm]").addEventListener("click", function () {
      if (pendingForm) { pendingForm.dataset.confirmed = "1"; pendingForm.submit(); }
    });
    modal.addEventListener("click", function (e) { if (e.target === modal) modal.hidden = true; });
  }

  /* ---------- 4. Table search / filter / sort ---------- */
  function applyFilters(table) {
    var text = (table._search || "").toLowerCase();
    var col = table._column, colValue = table._columnValue || "";
    var visible = 0;
    table.querySelectorAll("tbody tr").forEach(function (row) {
      var matchText = row.textContent.toLowerCase().indexOf(text) !== -1;
      var matchCol = !colValue || (row.cells[col] && row.cells[col].textContent.trim() === colValue);
      row.hidden = !(matchText && matchCol);
      if (!row.hidden) visible++;
    });
    var empty = table.parentElement.parentElement.querySelector(".no-results") ||
                table.parentElement.querySelector(".no-results");
    if (empty) empty.hidden = visible !== 0;
  }
  document.querySelectorAll("[data-filter-table]").forEach(function (input) {
    var table = document.querySelector(input.dataset.filterTable);
    input.addEventListener("input", function () { table._search = input.value; applyFilters(table); });
  });
  document.querySelectorAll("[data-filter-column]").forEach(function (select) {
    var table = document.querySelector(select.dataset.filterColumn);
    select.addEventListener("change", function () {
      table._column = parseInt(select.dataset.column, 10);
      table._columnValue = select.value;
      applyFilters(table);
    });
  });
  document.querySelectorAll("th[data-sort]").forEach(function (th) {
    th.addEventListener("click", function () {
      var table = th.closest("table");
      var index = Array.prototype.indexOf.call(th.parentElement.children, th);
      var asc = th.dataset.dir !== "asc";
      table.querySelectorAll("th[data-sort]").forEach(function (h) { delete h.dataset.dir; });
      th.dataset.dir = asc ? "asc" : "desc";
      var rows = Array.prototype.slice.call(table.tBodies[0].rows);
      rows.sort(function (a, b) {
        var x = cellValue(a.cells[index]), y = cellValue(b.cells[index]);
        if (x < y) return asc ? -1 : 1;
        if (x > y) return asc ? 1 : -1;
        return 0;
      });
      rows.forEach(function (r) { table.tBodies[0].appendChild(r); });
    });
  });
  function cellValue(cell) {
    if (!cell) return "";
    // Prefer the data-value attribute (exact number); otherwise use the visible text
    var raw = cell.dataset.value !== undefined ? cell.dataset.value : cell.textContent.trim().toLowerCase();
    return /^-?\d+(\.\d+)?$/.test(raw) ? parseFloat(raw) : raw;
  }

  /* ---------- 5. Counting numbers ---------- */
  function countUp(el) {
    var target = parseFloat(el.dataset.count);
    var decimals = parseInt(el.dataset.decimals || "0", 10);
    if (isNaN(target)) return;
    var start = performance.now(), duration = 1100;
    function frame(now) {
      var t = Math.min(1, (now - start) / duration);
      var eased = 1 - Math.pow(1 - t, 3);
      el.textContent = (target * eased).toFixed(decimals);
      if (t < 1) requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  }
  document.querySelectorAll("[data-count]").forEach(countUp);

  /* ---------- 6. Mobile sidebar ---------- */
  document.querySelectorAll("[data-open-sidebar]").forEach(function (b) {
    b.addEventListener("click", function () { document.body.classList.add("sidebar-open"); });
  });
  document.querySelectorAll("[data-close-sidebar]").forEach(function (b) {
    b.addEventListener("click", function () { document.body.classList.remove("sidebar-open"); });
  });

  /* ---------- 7. Command palette (Ctrl + K) ---------- */
  var palette = document.getElementById("palette");
  var dataTag = document.getElementById("palette-data");
  if (palette && dataTag) {
    var items = JSON.parse(dataTag.textContent);
    var input = palette.querySelector("input");
    var list = palette.querySelector(".palette-list");
    var active = 0, shown = [];

    function render() {
      var q = input.value.toLowerCase();
      shown = items.filter(function (it) { return it.label.toLowerCase().indexOf(q) !== -1; });
      active = Math.min(active, Math.max(0, shown.length - 1));
      list.innerHTML = "";
      shown.forEach(function (it, i) {
        var li = document.createElement("li");
        li.textContent = it.label;
        if (i === active) li.className = "active";
        li.addEventListener("click", function () { window.location = it.url; });
        list.appendChild(li);
      });
      if (!shown.length) list.innerHTML = "<li class='none'>No matching page</li>";
    }
    function open() { palette.hidden = false; input.value = ""; active = 0; render(); input.focus(); }
    function close() { palette.hidden = true; }

    document.addEventListener("keydown", function (e) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); palette.hidden ? open() : close(); }
      if (palette.hidden) return;
      if (e.key === "Escape") close();
      if (e.key === "ArrowDown") { active = Math.min(active + 1, shown.length - 1); render(); e.preventDefault(); }
      if (e.key === "ArrowUp") { active = Math.max(active - 1, 0); render(); e.preventDefault(); }
      if (e.key === "Enter" && shown[active]) window.location = shown[active].url;
    });
    input.addEventListener("input", function () { active = 0; render(); });
    palette.addEventListener("click", function (e) { if (e.target === palette) close(); });
    document.querySelectorAll("[data-open-palette]").forEach(function (b) { b.addEventListener("click", open); });
  }
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && modal && !modal.hidden) modal.hidden = true;
  });

  /* ---------- 8. Misc ---------- */
  document.querySelectorAll("select[data-autosubmit]").forEach(function (s) {
    s.addEventListener("change", function () { s.form.submit(); });
  });
  document.querySelectorAll("[data-print]").forEach(function (b) {
    b.addEventListener("click", function () { window.print(); });
  });
  document.querySelectorAll("[data-peek]").forEach(function (b) {
    b.addEventListener("click", function () {
      var field = document.querySelector(b.dataset.peek);
      var hidden = field.type === "password";
      field.type = hidden ? "text" : "password";
      b.textContent = hidden ? "hide" : "show";
    });
  });

  // Bars grow when they scroll into view
  var growers = document.querySelectorAll(".bar-fill, .column-bar, .mini-progress div");
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); } });
    }, { threshold: 0.2 });
    growers.forEach(function (g) { io.observe(g); });
  } else {
    growers.forEach(function (g) { g.classList.add("in"); });
  }
})();
