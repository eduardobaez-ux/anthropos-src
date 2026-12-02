// Motor ANTRO extraído de 'Calculadora cineantropométrica - ECharts.html' (referencia para pruebas)
const ANTRO = (function () {
  'use strict';
  const isF = v => typeof v === 'number' && Number.isFinite(v);
  const PH_H = 170.18, PH_SIT = 89.92;

  // ---------- variables (clave, nombre, unidad, Phantom [P, s, d]) ----------
  // Phantom: Ross & Wilson (1974); Ross & Marfell-Jones (1991). d = exponente dimensional.
  const GROUPS = [
    { id: 'bas', name: 'Básicas', tol: 'otros', vars: [
      ['peso', 'Masa corporal', 'kg', [64.58, 8.60, 3]],
      ['talla', 'Estatura', 'cm', null],
      ['sentado', 'Talla sentado', 'cm', [89.92, 4.50, 1]],
      ['env', 'Envergadura', 'cm', [172.35, 7.41, 1]]] },
    { id: 'pl', name: 'Pliegues cutáneos', tol: 'pliegues', vars: [
      ['tri', 'Tríceps', 'mm', [15.4, 4.47, 1]],
      ['sub', 'Subescapular', 'mm', [17.2, 5.07, 1]],
      ['bic', 'Bíceps', 'mm', [8.0, 2.0, 1]],
      ['cres', 'Cresta ilíaca', 'mm', [22.4, 6.80, 1]],
      ['supra', 'Supraespinal', 'mm', [15.4, 4.47, 1]],
      ['abd', 'Abdominal', 'mm', [25.4, 7.78, 1]],
      ['mus_p', 'Muslo frontal', 'mm', [27.0, 8.33, 1]],
      ['pan_p', 'Pantorrilla medial', 'mm', [16.0, 4.67, 1]]] },
    { id: 'pe', name: 'Perímetros', tol: 'otros', vars: [
      ['cab', 'Cabeza', 'cm', [56.0, 1.44, 1]],
      ['cue', 'Cuello', 'cm', [34.91, 1.73, 1]],
      ['brel', 'Brazo relajado', 'cm', [26.89, 2.33, 1]],
      ['bflex', 'Brazo flexionado en tensión', 'cm', [29.41, 2.37, 1]],
      ['ant', 'Antebrazo máximo', 'cm', [25.13, 1.41, 1]],
      ['mun', 'Muñeca', 'cm', [16.35, 0.72, 1]],
      ['tor', 'Tórax mesoesternal', 'cm', [87.86, 5.18, 1]],
      ['cin', 'Cintura (mínima)', 'cm', [71.91, 4.45, 1]],
      ['cad', 'Cadera (máxima)', 'cm', [94.67, 5.58, 1]],
      ['mmax', 'Muslo (1 cm del pliegue glúteo)', 'cm', [55.82, 4.23, 1]],
      ['mmed', 'Muslo medio', 'cm', null],
      ['pan', 'Pantorrilla máxima', 'cm', [35.25, 2.30, 1]],
      ['tob', 'Tobillo mínimo', 'cm', [21.71, 1.33, 1]]] },
    { id: 'di', name: 'Diámetros', tol: 'otros', vars: [
      ['biac', 'Biacromial', 'cm', [38.04, 1.92, 1]],
      ['tort', 'Tórax transverso', 'cm', [27.92, 1.74, 1]],
      ['torap', 'Tórax anteroposterior', 'cm', [17.50, 1.38, 1]],
      ['biil', 'Biiliocrestídeo', 'cm', [28.84, 1.75, 1]],
      ['hum', 'Húmero (biepicondilar)', 'cm', [6.48, 0.35, 1]],
      ['fem', 'Fémur (biepicondilar)', 'cm', [9.52, 0.48, 1]],
      ['bie', 'Muñeca (biestiloideo)', 'cm', [5.21, 0.28, 1]],
      ['bim', 'Tobillo (bimaleolar)', 'cm', [6.68, 0.36, 1]]] },
    { id: 'lo', name: 'Longitudes', tol: 'otros', vars: [
      ['acr', 'Acromial-radial', 'cm', [32.53, 1.77, 1]],
      ['rad', 'Radial-estiloidea', 'cm', [24.57, 1.37, 1]],
      ['dac', 'Medioestiloidea-dactilar', 'cm', [18.85, 0.85, 1]],
      ['ilio', 'Altura ilioespinal', 'cm', [94.11, 4.71, 1]],
      ['troc', 'Altura trocantérea', 'cm', [86.32, 4.32, 1]],
      ['trtib', 'Trocantérea-tibial lateral', 'cm', [41.37, 2.48, 1]],
      ['tibl', 'Altura tibial lateral', 'cm', [44.82, 2.56, 1]],
      ['tibm', 'Tibial medial-maleolar medial', 'cm', [36.81, 2.10, 1]],
      ['pie', 'Pie', 'cm', [25.50, 1.16, 1]]] }];
  const VAR = {}; GROUPS.forEach(g => g.vars.forEach(v => { VAR[v[0]] = { key: v[0], name: v[1], unit: v[2], ph: v[3], group: g.id, tol: g.tol }; }));

  // ---------- réplicas, valor final y ETM ----------
  // Tolerancias ISAK para el ETM intraevaluador (%): nivel 1 = 7,5 / 1,5; niveles 2-4 = 5 / 1.
  const TOL = { n1: { pliegues: 7.5, otros: 1.5 }, n2: { pliegues: 5, otros: 1 } };
  const median = a => { const s = [...a].sort((p, q) => p - q), n = s.length; return n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2; };
  const mean = a => a.reduce((s, v) => s + v, 0) / a.length;
  // m: [m1, m2, m3]; final = mediana con 3 medidas, media con 2 (criterio ISAK)
  function finalValue(m) {
    const v = (m || []).filter(isF);
    if (!v.length) return null;
    return v.length >= 3 ? median(v.slice(0, 3)) : mean(v);
  }
  // diferencia entre las dos primeras medidas, como % de su media, y si exige 3.ª medida
  function replicate(m, tolPct) {
    const v = (m || []).filter(isF);
    const out = { n: v.length, final: finalValue(m), diffPct: null, tem: null, temPct: null, needThird: false };
    if (isF(m[0]) && isF(m[1])) {
      const mm = (m[0] + m[1]) / 2; out.diffPct = mm ? Math.abs(m[0] - m[1]) / mm * 100 : 0;
      out.needThird = out.diffPct > tolPct && !isF(m[2]);
    }
    if (v.length >= 2) { const mu = mean(v); const sd = Math.sqrt(v.reduce((s, x) => s + (x - mu) ** 2, 0) / (v.length - 1)); out.tem = sd; out.temPct = mu ? sd / mu * 100 : null; }
    return out;
  }
  // ETM de un grupo de sujetos con 2 o 3 medidas cada uno (DE intrasujeto agrupada; Perini et al., 2005)
  function temGroup(rows) {
    const R = rows.map(r => r.filter(isF)).filter(r => r.length >= 2);
    if (!R.length) return null;
    let ss = 0, df = 0, all = [];
    R.forEach(r => { const mu = mean(r); r.forEach(x => { ss += (x - mu) ** 2; all.push(x); }); df += r.length - 1; });
    const tem = Math.sqrt(ss / df), gm = mean(all);
    const sdTot = Math.sqrt(all.reduce((s, x) => s + (x - gm) ** 2, 0) / (all.length - 1));
    const rel = sdTot > 0 ? 1 - tem * tem / (sdTot * sdTot) : null;
    return { n: R.length, k: Math.max(...R.map(r => r.length)), tem, temPct: gm ? tem / gm * 100 : null, mean: gm, R: rel };
  }

  // ---------- utilidades ----------
  const need = (V, keys) => keys.filter(k => !isF(V[k]));
  const ageOf = (birth, evalDate) => { if (!(birth instanceof Date) || !(evalDate instanceof Date)) return null; const a = (evalDate - birth) / (365.25 * 864e5); return a > 0 && a < 120 ? a : null; };
  function bsa(peso, talla, sexo, edad) { // Kerr (1988): constantes de superficie corporal
    if (!isF(peso) || !isF(talla)) return null;
    const c = isF(edad) && edad <= 12 ? 70.691 : sexo === 'M' ? 68.308 : 73.704;
    return c * Math.pow(peso, 0.425) * Math.pow(talla, 0.725) / 10000;
  }

  // ---------- fraccionamiento en 5 componentes (Kerr, 1988) ----------
  const KERR_NEEDS = ['peso', 'talla', 'sentado', 'tri', 'sub', 'supra', 'abd', 'mus_p', 'pan_p', 'cab', 'brel', 'ant', 'tor', 'cin', 'mmax', 'pan', 'tort', 'torap', 'biac', 'biil', 'hum', 'fem'];
  function kerr(V, sexo, edad, opt) {
    opt = opt || {};
    const miss = need(V, KERR_NEEDS); if (!sexo) miss.push('sexo');
    if (miss.length) return { ok: false, missing: miss };
    const H = V.talla, k = PH_H / H, k3 = k ** 3, PI = Math.PI;
    const S = bsa(V.peso, H, sexo, edad), thick = sexo === 'M' ? 2.07 : 1.96;
    const piel = S * thick * 1.05;
    const s6 = V.tri + V.sub + V.supra + V.abd + V.mus_p + V.pan_p;
    const zA = (s6 * k - 116.41) / 34.79, adip = (zA * 5.85 + 25.6) / k3;
    const corr = { brazo: V.brel - PI * V.tri / 10, torax: V.tor - PI * V.sub / 10, muslo: V.mmax - PI * V.mus_p / 10, pant: V.pan - PI * V.pan_p / 10, cintura: V.cin - PI * V.abd / 10 };
    const sM = corr.brazo + V.ant + corr.torax + corr.muslo + corr.pant;
    const zM = (sM * k - 207.21) / 13.74, musc = (zM * 5.4 + 24.5) / k3;
    const ks = PH_SIT / V.sentado;
    const sR = V.torap + V.tort + corr.cintura;
    const zR = (sR * ks - 109.35) / 7.08, resid = (zR * 1.24 + 6.1) / ks ** 3;
    const zH = (V.cab - 56) / 1.44, oseaCab = zH * 0.18 + 1.20;
    const sB = V.biac + V.biil + 2 * V.hum + 2 * V.fem;
    const zB = (sB * k - 98.88) / 5.33, oseaCue = (zB * 1.34 + 6.7) / k3;
    const osea = oseaCab + oseaCue;
    const est = piel + adip + musc + resid + osea, dif = est - V.peso, difPct = dif / V.peso * 100;
    const adj = m => opt.ajustar ? m - dif * (m / est) : m;
    const comp = [
      { k: 'adip', name: 'Masa adiposa', kg: adip, z: zA },
      { k: 'musc', name: 'Masa muscular', kg: musc, z: zM },
      { k: 'osea', name: 'Masa ósea', kg: osea, z: zB, sub: [['cabeza', oseaCab, zH], ['cuerpo', oseaCue, zB]] },
      { k: 'resid', name: 'Masa residual', kg: resid, z: zR },
      { k: 'piel', name: 'Masa de piel', kg: piel, z: null }];
    comp.forEach(c => { c.raw = c.kg; c.kg = adj(c.kg); c.pctPeso = c.kg / V.peso * 100; c.pctEst = c.raw / est * 100; c.idx = c.kg / (H / 100) ** 2; });
    return { ok: true, comp, est, dif, difPct, valid: Math.abs(difPct) <= 5, bsa: S, corr, sums: { s6, sM, sR, sB }, ajustado: !!opt.ajustar,
      by: Object.fromEntries(comp.map(c => [c.k, c])) };
  }

  // ---------- somatotipo de Heath-Carter (Carter y Heath, 1990) ----------
  const SOMA_NEEDS = ['peso', 'talla', 'tri', 'sub', 'supra', 'hum', 'fem', 'bflex', 'pan', 'pan_p'];
  function somatotype(V) {
    const miss = need(V, SOMA_NEEDS); if (miss.length) return { ok: false, missing: miss };
    const H = V.talla, X3 = (V.tri + V.sub + V.supra) * (PH_H / H);
    const endo = -0.7182 + 0.1451 * X3 - 0.00068 * X3 ** 2 + 0.0000014 * X3 ** 3;
    const meso = 0.858 * V.hum + 0.601 * V.fem + 0.188 * (V.bflex - V.tri / 10) + 0.161 * (V.pan - V.pan_p / 10) - 0.131 * H + 4.5;
    const hwr = H / Math.cbrt(V.peso);
    let ecto = hwr >= 40.75 ? 0.732 * hwr - 28.58 : hwr > 38.25 ? 0.463 * hwr - 17.63 : 0.1;
    if (ecto < 0.1) ecto = 0.1;
    return somaFrom(endo, meso, ecto, { X3, hwr });
  }
  function somaFrom(endo, meso, ecto, extra) {
    const X = ecto - endo, Y = 2 * meso - (endo + ecto);
    return Object.assign({ ok: true, endo, meso, ecto, X, Y, cls: classify(endo, meso, ecto) }, extra || {});
  }
  // 13 categorías de Carter y Heath (1990): "iguales" si difieren ≤ 0,5
  function classify(en, me, ec) {
    const c = [['endo', en], ['meso', me], ['ecto', ec]];
    const d = (a, b) => Math.abs(a - b);
    if (d(en, me) <= 1 && d(me, ec) <= 1 && d(en, ec) <= 1) return 'Central';
    const s = c.slice().sort((a, b) => b[1] - a[1]);
    const N = { endo: ['endomorfo', 'endomórfico'], meso: ['mesomorfo', 'mesomórfico'], ecto: ['ectomorfo', 'ectomórfico'] };
    if (d(s[0][1], s[1][1]) <= 0.5) { // dos dominantes iguales
      const order = ['endo', 'meso', 'ecto'], pair = [s[0][0], s[1][0]].sort((a, b) => order.indexOf(a) - order.indexOf(b));
      const nm = { 'endo,meso': 'Mesomorfo-endomorfo', 'meso,ecto': 'Mesomorfo-ectomorfo', 'endo,ecto': 'Endomorfo-ectomorfo' };
      return nm[pair.join(',')];
    }
    const dom = s[0][0];
    if (d(s[1][1], s[2][1]) <= 0.5) return N[dom][0].charAt(0).toUpperCase() + N[dom][0].slice(1) + ' balanceado';
    return N[dom][0].charAt(0).toUpperCase() + N[dom][0].slice(1) + ' ' + N[s[1][0]][1];
  }
  // distancias entre somatotipos
  const sdd = (a, b) => Math.sqrt(3 * (a.X - b.X) ** 2 + (a.Y - b.Y) ** 2);
  const sad = (a, b) => Math.sqrt((a.endo - b.endo) ** 2 + (a.meso - b.meso) ** 2 + (a.ecto - b.ecto) ** 2);

  // ---------- proporcionalidad Phantom (Ross y Wilson, 1974) ----------
  function phantom(V) {
    if (!isF(V.talla)) return { ok: false, missing: ['talla'] };
    const k = PH_H / V.talla, rows = [];
    GROUPS.forEach(g => g.vars.forEach(([key, name, unit, ph]) => {
      if (!ph) return; const v = V[key]; if (!isF(v)) return;
      const [P, s, d] = ph, prop = v * Math.pow(k, d), z = (prop - P) / s;
      rows.push({ key, name, unit, group: g.id, v, prop, P, s, z });
    }));
    return { ok: true, rows };
  }

  // ---------- ecuaciones de 2 componentes y otros modelos ----------
  // pop: 'general' | 'deportista' | 'infantil'. sup: sitio usado como "suprailíaco" ('cres' o 'supra').
  const siri = D => (4.95 / D - 4.50) * 100, brozek = D => (4.57 / D - 4.142) * 100;
  const DW = { M: [[17, 20, 1.1620, 0.0630], [20, 30, 1.1631, 0.0632], [30, 40, 1.1422, 0.0544], [40, 50, 1.1620, 0.0700], [50, 73, 1.1715, 0.0779]],
               F: [[16, 20, 1.1549, 0.0678], [20, 30, 1.1599, 0.0717], [30, 40, 1.1423, 0.0632], [40, 50, 1.1333, 0.0612], [50, 69, 1.1339, 0.0645]] };
  const EQS = [
    { id: 'dw', name: 'Durnin y Womersley (1974) · por edad', ref: 'Durnin y Womersley, 1974', kind: 'D', sex: 'MF', age: s => s === 'M' ? [17, 72] : [16, 68], pop: ['general'],
      sites: () => ['bic', 'tri', 'sub', 'cres'], popTxt: 'Población general británica de 16 a 72 años; no desarrollada en deportistas.',
      f: (V, s, e) => { const L = Math.log10(V.bic + V.tri + V.sub + V.cres); const b = isF(e) ? DW[s].find(r => e >= r[0] && e < r[1]) : null; const [c, m] = b ? [b[2], b[3]] : s === 'M' ? [1.1765, 0.0744] : [1.1567, 0.0717]; return { D: c - m * L, note: b ? `tramo ${b[0]}–${b[1] - 1} años` : 'ecuación general (edad fuera de los tramos)' }; } },
    { id: 'dwg', name: 'Durnin y Womersley (1974) · general', ref: 'Durnin y Womersley, 1974', kind: 'D', sex: 'MF', age: s => s === 'M' ? [17, 72] : [16, 68], pop: ['general'],
      sites: () => ['bic', 'tri', 'sub', 'cres'], popTxt: 'Ecuación de todas las edades (hombres 17–72, mujeres 16–68).',
      f: (V, s) => { const L = Math.log10(V.bic + V.tri + V.sub + V.cres); return { D: s === 'M' ? 1.1765 - 0.0744 * L : 1.1567 - 0.0717 * L }; } },
    { id: 'withM', name: 'Withers et al. (1987) · hombres', ref: 'Withers et al., 1987', kind: 'D', sex: 'M', age: () => [15, 39], pop: ['deportista'],
      sites: () => ['tri', 'sub', 'bic', 'supra', 'abd', 'mus_p', 'pan_p'], popTxt: 'Deportistas varones australianos de 15 a 39 años.',
      f: V => ({ D: 1.0988 - 0.0004 * (V.tri + V.sub + V.bic + V.supra + V.abd + V.mus_p + V.pan_p) }) },
    { id: 'withF', name: 'Withers et al. (1987) · mujeres', ref: 'Withers et al., 1987b', kind: 'D', sex: 'F', age: () => [11, 41], pop: ['deportista'],
      sites: () => ['tri', 'sub', 'supra', 'pan_p'], popTxt: 'Deportistas mujeres australianas; ecuación logarítmica de 4 pliegues.',
      f: V => ({ D: 1.17484 - 0.07229 * Math.log10(V.tri + V.sub + V.supra + V.pan_p) }) },
    { id: 'sloanM', name: 'Sloan (1967) · hombres', ref: 'Sloan, 1967', kind: 'D', sex: 'M', age: () => [18, 26], pop: ['general'],
      sites: () => ['mus_p', 'sub'], popTxt: 'Universitarios sudafricanos de 18 a 26 años.',
      f: V => ({ D: 1.1043 - 0.001327 * V.mus_p - 0.001310 * V.sub }) },
    { id: 'sloanF', name: 'Sloan et al. (1962) · mujeres', ref: 'Sloan et al., 1962', kind: 'D', sex: 'F', age: () => [17, 25], pop: ['general'],
      sites: () => ['cres', 'tri'], popTxt: 'Universitarias de 17 a 25 años.',
      f: V => ({ D: 1.0764 - 0.00081 * V.cres - 0.00088 * V.tri }) },
    { id: 'jpF', name: 'Jackson et al. (1980) · mujeres, 3 pliegues', ref: 'Jackson et al., 1980', kind: 'D', sex: 'F', age: () => [18, 55], pop: ['general'],
      sites: () => ['tri', 'supra', 'mus_p'], popTxt: 'Mujeres adultas de 18 a 55 años. El "suprailíaco" de Jackson y Pollock (línea axilar anterior) se aproxima con el supraespinal ISAK.',
      f: (V, s, e) => { const S = V.tri + V.supra + V.mus_p; return isF(e) ? { D: 1.0994921 - 0.0009929 * S + 0.0000023 * S * S - 0.0001392 * e } : { err: 'requiere la edad' }; } },
    { id: 'yuh', name: 'Yuhasz (1974)', ref: 'Yuhasz, 1974', kind: 'pct', sex: 'MF', age: () => [18, 30], pop: ['deportista'],
      sites: o => ['tri', 'sub', o.sup, 'abd', 'mus_p', 'pan_p'], popTxt: 'Deportistas de 18 a 30 años (ecuación original).',
      f: (V, s, e, o) => { const S = V.tri + V.sub + V[o.sup] + V.abd + V.mus_p + V.pan_p; return { pct: s === 'M' ? 0.097 * S + 3.64 : 0.143 * S + 4.56 }; } },
    { id: 'yuhC', name: 'Yuhasz modificada por Carter (1982)', ref: 'Carter, 1982', kind: 'pct', sex: 'MF', age: () => [17, 35], pop: ['deportista'],
      sites: () => ['tri', 'sub', 'supra', 'abd', 'mus_p', 'pan_p'], popTxt: 'Deportistas (Montreal Olympic Games Anthropological Project); usa los 6 pliegues ISAK.',
      f: (V, s) => { const S = V.tri + V.sub + V.supra + V.abd + V.mus_p + V.pan_p; return { pct: s === 'M' ? 0.1051 * S + 2.585 : 0.1548 * S + 3.580 }; } },
    { id: 'faul', name: 'Faulkner (1968)', ref: 'Faulkner, 1968', kind: 'pct', sex: 'MF', age: () => [18, 40], pop: ['deportista'],
      sites: o => ['tri', 'sub', o.sup, 'abd'], popTxt: 'Nadadores varones; se usa en ambos sexos, con tendencia a subestimar en mujeres.',
      f: (V, s, e, o) => ({ pct: 0.153 * (V.tri + V.sub + V[o.sup] + V.abd) + 5.783 }) },
    { id: 'evans', name: 'Evans et al. (2005) · deportistas, 3 pliegues', ref: 'Evans et al., 2005', kind: 'pct', sex: 'MF', age: () => [18, 25], pop: ['deportista'],
      sites: () => ['abd', 'mus_p', 'tri'], popTxt: 'Deportistas universitarios (modelo de 4 compartimentos como criterio). Supone etnia no afrodescendiente (término = 0).',
      f: (V, s) => ({ pct: 8.997 + 0.24658 * (V.abd + V.mus_p + V.tri) - 6.343 * (s === 'M' ? 1 : 0) }) },
    { id: 'slau', name: 'Slaughter et al. (1988) · tríceps + pantorrilla', ref: 'Slaughter et al., 1988', kind: 'pct', sex: 'MF', age: () => [8, 18], pop: ['infantil'],
      sites: () => ['tri', 'pan_p'], popTxt: 'Niños y adolescentes de 8 a 18 años.',
      f: (V, s) => ({ pct: s === 'M' ? 0.735 * (V.tri + V.pan_p) + 1.0 : 0.610 * (V.tri + V.pan_p) + 5.1 }) }];
  const POPN = { general: 'población general', deportista: 'deportistas', infantil: 'niños y adolescentes' };
  // o: {sexo:'M'|'F', edad, pop, sup:'cres'|'supra', conv:'siri'|'brozek'}
  function twoComp(V, o) {
    const conv = o.conv === 'brozek' ? brozek : siri;
    return EQS.map(q => {
      const r = { id: q.id, name: q.name, ref: q.ref, popTxt: q.popTxt, kind: q.kind, alerts: [], status: 'ok' };
      if (!o.sexo) { r.status = 'na'; r.alerts.push('Falta el sexo.'); return r; }
      if (!q.sex.includes(o.sexo)) { r.status = 'na'; r.alerts.push(`Solo para ${q.sex === 'M' ? 'hombres' : 'mujeres'}.`); return r; }
      const sites = q.sites(o), miss = need(V, sites.concat(['peso']));
      if (miss.length) { r.status = 'na'; r.missing = miss; r.alerts.push('Faltan: ' + miss.map(k => VAR[k] ? VAR[k].name.toLowerCase() : k).join(', ') + '.'); return r; }
      const out = q.f(V, o.sexo, o.edad, o);
      if (out.err) { r.status = 'na'; r.alerts.push('La ecuación ' + out.err + '.'); return r; }
      if (out.D != null) { r.D = out.D; r.pct = conv(out.D); r.conv = o.conv === 'brozek' ? 'Brozek' : 'Siri'; } else r.pct = out.pct;
      if (out.note) r.note = out.note;
      const [a0, a1] = q.age(o.sexo);
      if (q.pop[0] === 'infantil' && isF(o.edad) && o.edad > 18.99) { r.status = 'na'; r.alerts = [`Solo para ${a0}–${a1} años.`]; delete r.pct; delete r.D; return r; }
      if (!isF(o.edad)) r.alerts.push('Sin edad: no se puede comprobar el rango de la ecuación.');
      else if (o.edad < a0 || o.edad > a1) r.alerts.push(`Edad fuera del rango de validación (${a0}–${a1} años).`);
      if (o.pop && !q.pop.includes(o.pop)) r.alerts.push(`Desarrollada en ${q.pop.map(p => POPN[p]).join(' / ')}; el evaluado es de ${POPN[o.pop]}.`);
      if (o.pop !== 'infantil' && isF(o.edad) && o.edad < 18 && q.pop[0] !== 'infantil') r.alerts.push('Evaluado menor de 18 años: preferir ecuaciones pediátricas.');
      if (q.id === 'jpF' || ((q.id === 'yuh' || q.id === 'faul') && o.sup)) r.alerts.push(q.id === 'jpF' ? 'Sitio aproximado: suprailíaco ≈ supraespinal ISAK.' : `"Suprailíaco" tomado como ${o.sup === 'cres' ? 'cresta ilíaca' : 'supraespinal'}.`);
      if (!(r.pct > 2 && r.pct < 60)) { r.alerts.push('Resultado fuera de un rango fisiológico plausible.'); }
      r.status = r.alerts.some(a => /fuera|Desarrollada|menor|plausible/.test(a)) ? 'warn' : 'ok';
      r.fatKg = V.peso * r.pct / 100; r.ffmKg = V.peso - r.fatKg;
      return r;
    });
  }
  // Masa muscular esquelética (Lee et al., 2000)
  function leeSMM(V, sexo, edad, etnia) {
    const miss = need(V, ['talla', 'brel', 'tri', 'mmed', 'mus_p', 'pan', 'pan_p']); if (!sexo) miss.push('sexo'); if (!isF(edad)) miss.push('edad');
    if (miss.length) return { ok: false, missing: miss };
    const PI = Math.PI, cag = V.brel - PI * V.tri / 10, ctg = V.mmed - PI * V.mus_p / 10, ccg = V.pan - PI * V.pan_p / 10;
    const race = { asiatica: -2.0, afro: 1.1 }[etnia] || 0;
    const smm = (V.talla / 100) * (0.00744 * cag * cag + 0.00088 * ctg * ctg + 0.00441 * ccg * ccg) + 2.4 * (sexo === 'M' ? 1 : 0) - 0.048 * edad + race + 7.8;
    const alerts = []; if (edad < 20 || edad > 81) alerts.push('Edad fuera del rango de validación (20–81 años).');
    const imc = V.peso / (V.talla / 100) ** 2; if (imc >= 30) alerts.push('Validada en adultos no obesos (IMC < 30).');
    return { ok: true, smm, pct: V.peso ? smm / V.peso * 100 : null, alerts };
  }
  // 4 componentes (De Rose y Guimarães, 1980): grasa de Faulkner, hueso de Rocha (1975), residual de Würch, músculo por diferencia
  function fourComp(V, sexo, sup) {
    const miss = need(V, ['peso', 'talla', 'bie', 'fem', 'tri', 'sub', sup, 'abd']); if (!sexo) miss.push('sexo');
    if (miss.length) return { ok: false, missing: miss };
    const pctG = 0.153 * (V.tri + V.sub + V[sup] + V.abd) + 5.783, grasa = V.peso * pctG / 100;
    const h = V.talla / 100, osea = 3.02 * Math.pow(h * h * (V.bie / 100) * (V.fem / 100) * 400, 0.712);
    const resid = V.peso * (sexo === 'M' ? 0.241 : 0.209), musc = V.peso - grasa - osea - resid;
    return { ok: true, grasa, osea, resid, musc, pctG };
  }

  // ---------- índices ----------
  function indices(V, K, soma) {
    const r = (v, d) => isF(v) ? v : null, h = V.talla / 100, I = [];
    const add = (k, name, v, unit, note) => I.push({ k, name, v: r(v), unit: unit || '', note: note || '' });
    add('imc', 'Índice de masa corporal', V.peso / (h * h), 'kg·m⁻²');
    add('s6', 'Σ 6 pliegues', V.tri + V.sub + V.supra + V.abd + V.mus_p + V.pan_p, 'mm', 'tríceps, subescapular, supraespinal, abdominal, muslo, pantorrilla');
    add('s8', 'Σ 8 pliegues', V.tri + V.sub + V.bic + V.cres + V.supra + V.abd + V.mus_p + V.pan_p, 'mm');
    add('icc', 'Índice cintura/cadera', V.cin / V.cad, '');
    add('ict', 'Índice cintura/estatura', V.cin / V.talla, '');
    if (K && K.ok) { add('imo', 'Índice músculo/óseo', K.by.musc.kg / K.by.osea.kg, ''); add('iam', 'Índice adiposo/muscular', K.by.adip.kg / K.by.musc.kg, '');
      add('imm', 'Índice de masa muscular', K.by.musc.kg / (h * h), 'kg·m⁻²'); add('iad', 'Índice de masa adiposa', K.by.adip.kg / (h * h), 'kg·m⁻²'); }
    add('sc', 'Superficie corporal', K && K.ok ? K.bsa : null, 'm²');
    add('hwr', 'Índice ponderal (estatura/∛masa)', V.talla / Math.cbrt(V.peso), '');
    add('cor', 'Índice córmico', V.sentado / V.talla * 100, '%');
    add('man', 'Índice esquelético de Manouvrier', (V.talla - V.sentado) / V.sentado * 100, '');
    add('env', 'Envergadura relativa', V.env / V.talla * 100, '%');
    add('braq', 'Índice braquial', V.rad / V.acr * 100, '%');
    add('aci', 'Índice acromio-ilíaco', V.biil / V.biac * 100, '%');
    const amb = isF(V.brel) && isF(V.tri) ? (V.brel - Math.PI * V.tri / 10) ** 2 / (4 * Math.PI) : null;
    add('amb', 'Área muscular del brazo (no corregida)', amb, 'cm²');
    return I.filter(x => x.v != null);
  }

  return { GROUPS, VAR, TOL, finalValue, replicate, temGroup, ageOf, bsa, kerr, somatotype, somaFrom, classify, sdd, sad, phantom, twoComp, EQS, leeSMM, fourComp, indices, siri, brozek, isF, KERR_NEEDS, SOMA_NEEDS };
})();
module.exports = ANTRO;
