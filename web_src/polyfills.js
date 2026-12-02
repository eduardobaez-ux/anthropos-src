// Compatibilidad con navegadores antiguos (iPad con iOS 12–14, Android con Chrome antiguo).
// La sintaxis moderna se traduce al compilar (esbuild); aquí se completan funciones que faltan.
(function () {
  'use strict';
  if (!Object.fromEntries) Object.fromEntries = function (it) { var o = {}; Array.from(it).forEach(function (p) { o[p[0]] = p[1]; }); return o; };
  if (!Array.prototype.flat) Array.prototype.flat = function (d) { d = d === undefined ? 1 : d; return this.reduce(function (a, x) { return a.concat(Array.isArray(x) && d > 0 ? x.flat(d - 1) : x); }, []); };
  if (!String.prototype.replaceAll) String.prototype.replaceAll = function (a, b) { return this.split(a).join(b); };
  if (!Promise.allSettled) Promise.allSettled = function (ps) { return Promise.all(ps.map(function (p) { return Promise.resolve(p).then(function (v) { return { status: 'fulfilled', value: v }; }, function (r) { return { status: 'rejected', reason: r }; }); })); };
  if (!Element.prototype.closest) Element.prototype.closest = function (s) { var e = this; while (e && e.nodeType === 1) { if (e.matches(s)) return e; e = e.parentElement; } return null; };
  if (!Element.prototype.matches) Element.prototype.matches = Element.prototype.webkitMatchesSelector || Element.prototype.msMatchesSelector;
  if (!Element.prototype.toggleAttribute) Element.prototype.toggleAttribute = function (n, f) { if (f === undefined) f = !this.hasAttribute(n); if (f) this.setAttribute(n, ''); else this.removeAttribute(n); return f; };
  // Blob.arrayBuffer / text: Safari < 14
  function readAs(blob, kind) { return new Promise(function (res, rej) { var r = new FileReader(); r.onload = function () { res(r.result); }; r.onerror = function () { rej(r.error); }; r[kind](blob); }); }
  if (window.Blob && !Blob.prototype.arrayBuffer) Blob.prototype.arrayBuffer = function () { return readAs(this, 'readAsArrayBuffer'); };
  if (window.Blob && !Blob.prototype.text) Blob.prototype.text = function () { return readAs(this, 'readAsText'); };
  if (!window.queueMicrotask) window.queueMicrotask = function (f) { Promise.resolve().then(f); };
  // flex-gap no existe antes de Safari 14.1: se marca para aplicar márgenes de respaldo en CSS
  try {
    var f = document.createElement('div'); f.style.display = 'flex'; f.style.flexDirection = 'column'; f.style.rowGap = '1px';
    f.appendChild(document.createElement('div')); f.appendChild(document.createElement('div'));
    document.documentElement.appendChild(f); var ok = f.scrollHeight === 1; f.parentNode.removeChild(f);
    if (!ok) document.documentElement.className += ' no-flexgap';
  } catch (e) { /* sin efecto */ }
  // descarga de archivos: iOS < 13 no soporta <a download>
  window.__canDownload = 'download' in document.createElement('a') && !/iP(ad|hone|od).+OS (9|10|11|12)_/.test(navigator.userAgent);
  // táctil: se marca para usar controles más grandes
  if ('ontouchstart' in window || navigator.maxTouchPoints > 0) document.documentElement.className += ' touch';
})();
