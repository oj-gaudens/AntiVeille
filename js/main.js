(function () {
  "use strict";

  /* ---------- thème ---------- */
  var root = document.documentElement;
  var saved = null;
  try { saved = localStorage.getItem("av-theme"); } catch (e) {}
  if (!saved && window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches) saved = "dark";
  if (saved) root.setAttribute("data-theme", saved);

  document.getElementById("theme").addEventListener("click", function () {
    var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
    root.setAttribute("data-theme", next);
    try { localStorage.setItem("av-theme", next); } catch (e) {}
  });

  /* ---------- visionneuse d'interface ---------- */
  var captions = {
    minuteur: "Tape une durée, lance le minuteur. À la fin, la veille est de nouveau autorisée.",
    serveur: "Aucune limite de temps. L'ordinateur reste éveillé jusqu'à ce qu'on l'arrête ici.",
    parametres: "Distance, vitesse, fréquence et direction du mouvement de souris. Les changements sont appliqués en direct.",
    blocs: "Des blocs à assembler pour composer ses propres actions : déplacer, cliquer, appuyer, attendre, répéter."
  };
  var tabs = document.querySelectorAll(".viewer-tabs button");
  var panels = document.querySelectorAll(".panel");
  var caption = document.getElementById("caption");
  tabs.forEach(function (tab) {
    tab.addEventListener("click", function () {
      var id = tab.getAttribute("data-tab");
      tabs.forEach(function (t) { t.classList.toggle("on", t === tab); });
      panels.forEach(function (p) { p.classList.toggle("on", p.getAttribute("data-panel") === id); });
      caption.textContent = captions[id];
    });
  });

  /* ---------- essai du minuteur (même logique que l'application) ---------- */
  function parseDuration(s) {
    s = s.trim().toLowerCase().replace(/\s+/g, "");
    if (!s) return null;
    var m = s.match(/^(\d+):(\d{1,2})(?::(\d{1,2}))?$/);
    if (m) return (+m[1]) * 3600 + (+m[2]) * 60 + (+(m[3] || 0));
    if (/^\d+(\.\d+)?$/.test(s)) return parseFloat(s) * 60;
    m = s.match(/^(?:(\d+)h)?(?:(\d+)(?:min|m)?)?(?:(\d+)s)?$/);
    if (m && (m[1] || m[2] || m[3])) return (+(m[1] || 0)) * 3600 + (+(m[2] || 0)) * 60 + (+(m[3] || 0));
    return null;
  }
  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function fmt(sec) {
    sec = Math.max(0, Math.floor(sec));
    return Math.floor(sec / 3600) + ":" + pad(Math.floor(sec % 3600 / 60)) + ":" + pad(sec % 60);
  }

  var input = document.getElementById("dur");
  var oSec = document.getElementById("o-sec");
  var oFmt = document.getElementById("o-fmt");
  var oEnd = document.getElementById("o-end");
  function update() {
    var secs = parseDuration(input.value);
    if (secs === null) {
      input.classList.add("bad");
      oSec.textContent = oFmt.textContent = oEnd.textContent = "--";
      return;
    }
    input.classList.remove("bad");
    var end = new Date(Date.now() + secs * 1000);
    oSec.textContent = Math.round(secs);
    oFmt.textContent = fmt(secs);
    oEnd.textContent = pad(end.getHours()) + ":" + pad(end.getMinutes());
  }
  input.addEventListener("input", update);
  update();

  /* ---------- détection du système ---------- */
  var ua = navigator.userAgent;
  var mobile = /iPhone|iPad|Android/i.test(ua);
  var os = null;
  if (!mobile) {
    if (/Win/i.test(ua)) os = "windows";
    else if (/Mac/i.test(ua)) os = "mac";
    else if (/Linux|X11/i.test(ua)) os = "linux";
  }
  var files = {
    windows: ["downloads/AntiVeille-Windows.zip", "Windows"],
    mac: ["downloads/AntiVeille-macOS.zip", "macOS"],
    linux: ["downloads/AntiVeille-Linux.zip", "Linux"]
  };
  var cta = document.getElementById("cta");
  var note = document.getElementById("detected");
  if (os) {
    document.getElementById("r-" + os).classList.add("me");
    cta.href = files[os][0];
    cta.setAttribute("download", "");
    cta.textContent = "Télécharger pour " + files[os][1];
    note.textContent = "Système détecté : " + files[os][1] + ". La ligne correspondante est surlignée.";
  } else if (mobile) {
    note.textContent = "AntiVeille s'installe depuis un ordinateur (Windows, macOS ou Linux).";
  }

  /* ---------- apparition des sections ---------- */
  var items = document.querySelectorAll(".sec");
  items.forEach(function (el) { el.classList.add("reveal"); });
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { e.target.classList.add("seen"); io.unobserve(e.target); }
      });
    }, { threshold: 0.08 });
    items.forEach(function (el) { io.observe(el); });
  } else {
    items.forEach(function (el) { el.classList.add("seen"); });
  }
})();
