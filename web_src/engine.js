
// Motor de cálculo cineantropométrico (sin DOM). Se prueba con node y se incrusta en la calculadora.
// Fórmulas tomadas de la Planilla de Fraccionamiento Kineantropométrico (PFK, E. Báez San Martín, 2008),
// corregidas donde se apartaban de la fuente original, y de la literatura citada en cada bloque.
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
    // Solo se calcula un índice si todas sus variables existen (en el original, un vacío contaba como 0).
    const h = V.talla / 100, I = [];
    const ok = (...ks) => ks.every(k => isF(V[k]));
    const add = (k, name, cond, f, unit, note) => { if (!cond) return; const v = f(); if (isF(v)) I.push({ k, name, v, unit: unit || '', note: note || '' }); };
    add('imc', 'Índice de masa corporal', ok('peso', 'talla'), () => V.peso / (h * h), 'kg·m⁻²');
    add('s6', 'Σ 6 pliegues', ok('tri', 'sub', 'supra', 'abd', 'mus_p', 'pan_p'), () => V.tri + V.sub + V.supra + V.abd + V.mus_p + V.pan_p, 'mm', 'tríceps, subescapular, supraespinal, abdominal, muslo, pantorrilla');
    add('s8', 'Σ 8 pliegues', ok('tri', 'sub', 'bic', 'cres', 'supra', 'abd', 'mus_p', 'pan_p'), () => V.tri + V.sub + V.bic + V.cres + V.supra + V.abd + V.mus_p + V.pan_p, 'mm');
    add('icc', 'Índice cintura/cadera', ok('cin', 'cad'), () => V.cin / V.cad, '');
    add('ict', 'Índice cintura/estatura', ok('cin', 'talla'), () => V.cin / V.talla, '');
    if (K && K.ok) { add('imo', 'Índice músculo/óseo', true, () => K.by.musc.kg / K.by.osea.kg, ''); add('iam', 'Índice adiposo/muscular', true, () => K.by.adip.kg / K.by.musc.kg, '');
      add('imm', 'Índice de masa muscular', true, () => K.by.musc.kg / (h * h), 'kg·m⁻²'); add('iad', 'Índice de masa adiposa', true, () => K.by.adip.kg / (h * h), 'kg·m⁻²'); }
    add('sc', 'Superficie corporal', !!(K && K.ok), () => K.bsa, 'm²');
    add('hwr', 'Índice ponderal (estatura/∛masa)', ok('peso', 'talla'), () => V.talla / Math.cbrt(V.peso), '');
    add('cor', 'Índice córmico', ok('sentado', 'talla'), () => V.sentado / V.talla * 100, '%');
    add('man', 'Índice esquelético de Manouvrier', ok('sentado', 'talla'), () => (V.talla - V.sentado) / V.sentado * 100, '');
    add('env', 'Envergadura relativa', ok('env', 'talla'), () => V.env / V.talla * 100, '%');
    add('braq', 'Índice braquial', ok('rad', 'acr'), () => V.rad / V.acr * 100, '%');
    add('aci', 'Índice acromio-ilíaco', ok('biil', 'biac'), () => V.biil / V.biac * 100, '%');
    add('amb', 'Área muscular del brazo (no corregida)', ok('brel', 'tri'), () => (V.brel - Math.PI * V.tri / 10) ** 2 / (4 * Math.PI), 'cm²');
    return I;
  }

  // ---------- control de calidad de una evaluación ----------
  function validate(V, sexo, wanted) {
    const W = [];
    const P = phantom(V);
    if (P.ok) P.rows.forEach(r => { if (Math.abs(r.z) > 4 && r.group !== 'pl') W.push(`${r.name}: ${r.v.toFixed(1)} ${r.unit} da z Phantom = ${r.z.toFixed(1)}; valor poco plausible, revisa si está bien anotado.`); });
    if (!sexo) W.push('Falta el sexo: no se calculan Kerr ni las ecuaciones.');
    (wanted || ['kerr']).forEach(id => { const needs = id === 'kerr' ? KERR_NEEDS : id === 'soma' ? SOMA_NEEDS : null; if (!needs) return;
      const miss = need(V, needs); if (miss.length) W.push(`${id === 'kerr' ? 'Fraccionamiento de Kerr' : 'Somatotipo'} incompleto; faltan: ${miss.map(k => VAR[k] ? VAR[k].name.toLowerCase() : k).join(', ')}.`); });
    return W;
  }

  // ---------- seguimiento: métricas, ETM propagado y cambio mínimo detectable ----------
  const METRICS = [
    ['peso', 'Masa corporal', 'kg', 1], ['s6', 'Σ 6 pliegues', 'mm', 1], ['s8', 'Σ 8 pliegues', 'mm', 1],
    ['adip_kg', 'Masa adiposa', 'kg', 2], ['adip_pct', 'Masa adiposa', '%', 1], ['pct_yuhC', '% grasa (Yuhasz-Carter)', '%', 1],
    ['musc_kg', 'Masa muscular', 'kg', 2], ['musc_pct', 'Masa muscular', '%', 1], ['imo', 'Índice músculo/óseo', '', 2],
    ['iam', 'Índice adiposo/muscular', '', 3], ['osea_kg', 'Masa ósea', 'kg', 2], ['resid_kg', 'Masa residual', 'kg', 2],
    ['piel_kg', 'Masa de piel', 'kg', 2], ['imc', 'IMC', 'kg·m⁻²', 1], ['endo', 'Endomorfia', '', 2], ['meso', 'Mesomorfia', '', 2],
    ['ecto', 'Ectomorfia', '', 2], ['cin', 'Perímetro de cintura', 'cm', 1], ['ict', 'Índice cintura/estatura', '', 3],
    ['bflex', 'Brazo flexionado', 'cm', 1]].map(([key, label, unit, dec]) => ({ key, label, unit, dec }));
  function outcomes(V, sexo, edad, ajustar) {
    const K = kerr(V, sexo, edad, { ajustar }), S = somatotype(V), I = indices(V, K, S);
    const ix = k => { const x = I.find(i => i.k === k); return x ? x.v : null; };
    const s6 = ix('s6');
    const c = (k, f) => K.ok ? K.by[k][f || 'kg'] : null;
    return { peso: isF(V.peso) ? V.peso : null, s6, s8: ix('s8'), adip_kg: c('adip'), adip_pct: c('adip', 'pctPeso'),
      pct_yuhC: sexo && s6 != null && isF(V.peso) ? (sexo === 'M' ? 0.1051 * s6 + 2.585 : 0.1548 * s6 + 3.580) : null,
      musc_kg: c('musc'), musc_pct: c('musc', 'pctPeso'), imo: ix('imo'), iam: ix('iam'), osea_kg: c('osea'),
      resid_kg: c('resid'), piel_kg: c('piel'), imc: ix('imc'), endo: S.ok ? S.endo : null, meso: S.ok ? S.meso : null,
      ecto: S.ok ? S.ecto : null, cin: isF(V.cin) ? V.cin : null, ict: ix('ict'), bflex: isF(V.bflex) ? V.bflex : null };
  }
  // generador reproducible (mulberry32) + Box-Muller
  function rng(seed) { let a = seed >>> 0; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  // ETM propagado de cada métrica: se perturba cada medida con N(0, ETM) y se recalcula todo (Monte Carlo)
  function propagate(V0, sexo, edad, temPct, ajustar, n, seed) {
    n = n || 800; const u = rng(seed || 7), keys = Object.keys(V0).filter(k => isF(V0[k]));
    const sd = keys.map(k => V0[k] * (temPct[k] || 0) / 100);
    const acc = {}; METRICS.forEach(m => { acc[m.key] = []; });
    for (let i = 0; i < n; i++) {
      const V = Object.assign({}, V0);
      keys.forEach((k, j) => { const z = Math.sqrt(-2 * Math.log(u() || 1e-12)) * Math.cos(2 * Math.PI * u()); V[k] = V0[k] + z * sd[j]; });
      const o = outcomes(V, sexo, edad, ajustar);
      METRICS.forEach(m => { if (o[m.key] != null && isF(o[m.key])) acc[m.key].push(o[m.key]); });
    }
    const out = {};
    METRICS.forEach(m => { const a = acc[m.key]; if (a.length > 10) { const mu = a.reduce((s, x) => s + x, 0) / a.length; out[m.key] = Math.sqrt(a.reduce((s, x) => s + (x - mu) ** 2, 0) / (a.length - 1)); } else out[m.key] = null; });
    return out;
  }
  const Z95 = 1.959964, BASIC_DEFAULT = { peso: 0.2, talla: 0.2, sentado: 0.3, env: 0.3 };
  // ---------- fiabilidad test-retest: error típico de Hopkins (2000) ----------
  // TE = DE residual del ANOVA sujeto × día (con 2 días = DE(d)/√2); no incluye el sesgo entre días.
  function lgamma(x) { const c = [76.18009172947146, -86.50532032941677, 24.01409824083091, -1.231739572450155, 0.1208650973866179e-2, -0.5395239384953e-5];
    let y = x, t = x + 5.5; t -= (x + 0.5) * Math.log(t); let s = 1.000000000190015; for (let j = 0; j < 6; j++) s += c[j] / ++y; return -t + Math.log(2.5066282746310005 * s / x); }
  function gammp(a, x) {
    if (x <= 0) return 0; const gln = lgamma(a);
    if (x < a + 1) { let ap = a, s = 1 / a, d = 1 / a; for (let i = 0; i < 500; i++) { ap++; d *= x / ap; s += d; if (Math.abs(d) < Math.abs(s) * 1e-14) break; } return s * Math.exp(-x + a * Math.log(x) - gln); }
    let b = x + 1 - a, c = 1e300, d = 1 / b, h = d;
    for (let i = 1; i < 500; i++) { const an = -i * (i - a); b += 2; d = an * d + b; if (Math.abs(d) < 1e-300) d = 1e-300; c = b + an / c; if (Math.abs(c) < 1e-300) c = 1e-300; d = 1 / d; h *= d * c; if (Math.abs(d * c - 1) < 1e-14) break; }
    return 1 - Math.exp(-x + a * Math.log(x) - gln) * h;
  }
  function chi2q(p, df) { let lo = 0, hi = Math.max(10, df * 10); for (let i = 0; i < 200; i++) { const m = (lo + hi) / 2; if (gammp(df / 2, m / 2) < p) lo = m; else hi = m; } return (lo + hi) / 2; }
  function tq975(df) { const z = Z95; return z + (z ** 3 + z) / (4 * df) + (5 * z ** 5 + 16 * z ** 3 + 3 * z) / (96 * df ** 2) + (3 * z ** 7 + 19 * z ** 5 + 17 * z ** 3 - 15 * z) / (384 * df ** 3); }
  function anova2(Y) {
    const n = Y.length, k = Y[0].length; let gm = 0; Y.forEach(r => r.forEach(x => { gm += x; })); gm /= n * k;
    const sm = Y.map(r => r.reduce((a, x) => a + x, 0) / k), tm = []; for (let j = 0; j < k; j++) tm.push(Y.reduce((a, r) => a + r[j], 0) / n);
    let sse = 0; for (let i = 0; i < n; i++) for (let j = 0; j < k; j++) sse += (Y[i][j] - sm[i] - tm[j] + gm) ** 2;
    const sss = k * sm.reduce((a, m) => a + (m - gm) ** 2, 0), dfe = (n - 1) * (k - 1);
    return { gm, tm, mse: sse / dfe, mss: sss / (n - 1), dfe };
  }
  const MIN_N = 5, GOOD_N = 10, LOG_DERIVED = { s6: 1, s8: 1, adip_kg: 1, iam: 1 };
  function typicalError(Yin, log) {
    let Y = Yin.filter(r => r && r.length >= 2 && r.every(isF));
    if (Y.length < 3) return null;
    const k = Math.min(...Y.map(r => r.length)); Y = Y.map(r => r.slice(0, k)); const n = Y.length;
    const a = anova2(Y), te = Math.sqrt(a.mse), lo = te * Math.sqrt(a.dfe / chi2q(0.95, a.dfe)), hi = te * Math.sqrt(a.dfe / chi2q(0.05, a.dfe));
    const icc = a.mss + (k - 1) * a.mse > 0 ? (a.mss - a.mse) / (a.mss + (k - 1) * a.mse) : null;
    const d = Y.map(r => r[k - 1] - r[0]), md = d.reduce((s, x) => s + x, 0) / n, sdd = Math.sqrt(d.reduce((s, x) => s + (x - md) ** 2, 0) / (n - 1)), half = tq975(n - 1) * sdd / Math.sqrt(n);
    const temIsak = k === 2 ? Math.sqrt(d.reduce((s, x) => s + x * x, 0) / (2 * n)) : null;
    let cv = null, cvLo = null, cvHi = null;
    if (Y.every(r => r.every(x => x > 0))) { const tl = Math.sqrt(anova2(Y.map(r => r.map(Math.log))).mse), f = v => 100 * (Math.exp(v) - 1);
      cv = f(tl); cvLo = f(tl * Math.sqrt(a.dfe / chi2q(0.95, a.dfe))); cvHi = f(tl * Math.sqrt(a.dfe / chi2q(0.05, a.dfe))); }
    const tePct = a.gm ? te / a.gm * 100 : null, useLog = !!(log && cv != null), pct = useLog ? cv : tePct;
    return { n, k, media: a.gm, te, teLo: lo, teHi: hi, tePct, cv, cvLo, cvHi, log: useLog, pct,
      pctLo: useLog ? cvLo : (a.gm ? lo / a.gm * 100 : null), pctHi: useLog ? cvHi : (a.gm ? hi / a.gm * 100 : null),
      sesgo: md, sesgoLo: md - half, sesgoHi: md + half, icc, temIsak, cmd: Z95 * Math.SQRT2 * te, cmdPct: pct != null ? Z95 * Math.SQRT2 * pct : null,
      sesgoRel: (md - half > 0 || md + half < 0) && Math.abs(md) > 0.5 * te, prelim: n < GOOD_N };
  }
  // estudio: {sujetos:[{id, sexo, edad, dias:[{clave:valor}, …]}]}
  function analyzeStudy(study, tolLevel, ajustar) {
    const subs = (study.sujetos || []).filter(s => (s.dias || []).length >= 2), raw = {}, derived = {};
    Object.keys(VAR).forEach(k => { const r = typicalError(subs.map(s => s.dias.map(d => d ? d[k] : null)), VAR[k].group === 'pl');
      if (r) { r.tol = TOL[tolLevel || 'n2'][VAR[k].tol]; r.overTol = r.pct != null && r.pct > r.tol; raw[k] = r; } });
    const per = subs.map(s => s.dias.map(d => s.sexo ? outcomes(Object.assign({}, d), s.sexo, s.edad, ajustar) : {}));
    METRICS.forEach(m => { const r = typicalError(per.map(days => days.map(o => o[m.key])), !!LOG_DERIVED[m.key]); if (r) derived[m.key] = r; });
    return { n: subs.length, k: subs.reduce((a, s) => Math.max(a, s.dias.length), 0), raw, derived };
  }
  // ETM % por variable: estudio test-retest → ETM manual → réplicas de las evaluaciones → valor por defecto → tolerancia ISAK
  function temTable(Ms, tolLevel, userTem, rel) {
    const out = {}, rr = (rel && rel.raw) || {}, rl = (rel && rel.label) || 'estudio test-retest';
    Object.keys(VAR).forEach(k => {
      const g = temGroup(Ms.map(M => (M && M[k]) || []));
      let pct, src;
      let ap = true;   // «aplicable»: umbral propio del evaluador o de estas evaluaciones
      if (rr[k] && isF(rr[k].pct) && rr[k].n >= MIN_N) { pct = rr[k].pct; src = rl + (rr[k].log ? ' (CV log)' : ''); }
      else if (userTem && isF(userTem[k])) { pct = userTem[k]; src = 'ETM manual (réplicas intrasesión)'; }
      else if (g && g.n >= 2 && isF(g.temPct)) { pct = g.temPct; src = `réplicas M1–M3 (${g.n} sesiones)`; }
      else if (BASIC_DEFAULT[k]) { pct = BASIC_DEFAULT[k]; src = 'valor por defecto'; ap = false; }
      else { pct = TOL[tolLevel || 'n2'][VAR[k].tol]; src = 'tolerancia ISAK'; ap = false; }
      out[k] = { pct, src, aplicable: ap, tol: TOL[tolLevel || 'n2'][VAR[k].tol], n: g ? g.n : 0 };
    });
    return out;
  }
  // evals: [{V, M, sexo, edad}] en orden cronológico → valores, CMD95 por métrica
  function tracking(evals, opt) {
    opt = opt || {};
    const tt = temTable(evals.map(e => e.M), opt.tol, opt.userTem, opt.rel), tem = {};
    Object.keys(tt).forEach(k => { tem[k] = tt[k].pct; });
    const values = evals.map(e => outcomes(e.V, e.sexo, e.edad, opt.ajustar));
    const cmdOn = opt.cmdOn !== false, mdc = {}, mdcSrc = {};
    if (!cmdOn) { METRICS.forEach(m => { mdc[m.key] = null; }); return { values, mdc, mdcSrc, tem: tt, cmdOn, relLabel: '' }; }
    const props = evals.map((e, i) => propagate(e.V, e.sexo, e.edad, tem, opt.ajustar, opt.n || 800, 7 + i));
    METRICS.forEach(m => { const v = props.map(p => p[m.key]).filter(isF); mdc[m.key] = v.length ? Z95 * Math.SQRT2 * v.reduce((s, x) => s + x, 0) / v.length : null; if (mdc[m.key] != null) mdcSrc[m.key] = 'propagado (Monte Carlo)'; });
    const der = (opt.rel && opt.rel.derived) || {};
    Object.keys(der).forEach(k => { const r = der[k], vs = values.map(o => o[k]).filter(isF); if (!vs.length || r.n < MIN_N) return;
      mdc[k] = r.log && isF(r.pct) ? Z95 * Math.SQRT2 * r.pct / 100 * vs.reduce((s, x) => s + x, 0) / vs.length : r.cmd; mdcSrc[k] = 'error típico directo del estudio test-retest'; });
    return { values, mdc, mdcSrc, tem: tt, cmdOn, relLabel: (opt.rel && opt.rel.label) || '' };
  }

  // ---------- mapa corporal: valor anterior, actual y cambio de cada pliegue y perímetro ----------
  // (misma regla que tracking.site_changes en Python: el mapa, la tabla y el PDF usan estas filas)
  const SITES = { tri: ['pliegue', 'posterior', 'lateral'], sub: ['pliegue', 'posterior', 'lateral'], bic: ['pliegue', 'anterior', 'lateral'],
    cres: ['pliegue', 'anterior', 'lateral'], supra: ['pliegue', 'anterior', 'lateral'], abd: ['pliegue', 'anterior', 'lateral'],
    mus_p: ['pliegue', 'anterior', 'lateral'], pan_p: ['pliegue', 'anterior', 'lateral'], cue: ['perimetro', 'anterior', 'centro'],
    brel: ['perimetro', 'anterior', 'lateral'], bflex: ['perimetro', 'anterior', 'lateral'], ant: ['perimetro', 'anterior', 'lateral'],
    mun: ['perimetro', 'anterior', 'lateral'], tor: ['perimetro', 'anterior', 'centro'], cin: ['perimetro', 'anterior', 'centro'],
    cad: ['perimetro', 'posterior', 'centro'], mmax: ['perimetro', 'posterior', 'lateral'], mmed: ['perimetro', 'anterior', 'lateral'],
    pan: ['perimetro', 'posterior', 'lateral'], tob: ['perimetro', 'anterior', 'lateral'] };
  const SITE_TEXT = { aumento: 'Aumento que supera el CMD95', disminucion: 'Disminución que supera el CMD95', no_supera: 'No supera el CMD95', no_disponible: 'CMD95 no disponible' };
  const SITE_SHORT = { aumento: 'supera el CMD95', disminucion: 'supera el CMD95', no_supera: 'no supera el CMD95', no_disponible: 'CMD95 no disponible' };
  // evals: [{V, date}] cronológicas; tem: temTable; ref 'prev' | 'first'
  function siteChanges(evals, tem, cmdOn, keys, ref, side) {
    const out = [];
    (keys || Object.keys(SITES)).filter(k => SITES[k]).forEach(k => {
      const s = evals.filter(e => isF(e.V[k]));
      if (s.length < 2) return;
      const B = s[s.length - 1], A0 = ref === 'first' ? s[0] : s[s.length - 2], a = A0.V[k], b = B.V[k], d = b - a;
      let cmd = null, estado = null;
      if (cmdOn !== false) {
        const t = tem[k];
        if (t && t.aplicable) { cmd = Z95 * Math.SQRT2 * t.pct / 100 * (a + b) / 2; estado = Math.abs(d) > cmd ? (d > 0 ? 'aumento' : 'disminucion') : 'no_supera'; }
        else estado = 'no_disponible';
      }
      const [tipo, vista, lado] = SITES[k];
      out.push({ key: k, nombre: VAR[k].name, tipo, unidad: VAR[k].unit, dec: 1, vista: vista + ' · ' + (lado === 'centro' ? 'línea media' : 'lado ' + (side || 'derecho')),
        anterior: a, actual: b, fechaAnterior: A0.date, fechaActual: B.date, delta: d, cmd95: cmd, fuenteCmd: cmd != null ? tem[k].src : '',
        estado, texto: SITE_TEXT[estado] || '', corto: SITE_SHORT[estado] || '' });
    });
    return out;
  }

  // ---------- referencias externas: OMS 2007 (IMC para la edad) y Khamis–Roche 1995 (port de pfk/oms.py y khamis_roche.py) ----------
  // las tablas se inyectan en REF (la página las trae incrustadas; las pruebas las leen de pfk/assets)
  const REF = { oms: null, kr: null };
  function NoCalc(msg) { this.message = msg; }
  const OMS_REF = 'OMS 2007, IMC para la edad (5–19 años)', OMS_LO = 61, OMS_HI = 228;
  function omsLMS(sx, m) {
    const t = REF.oms && REF.oms.sexo[sx]; if (!t) throw new NoCalc('faltan las tablas OMS 2007');
    if (m < OMS_LO || m > OMS_HI) throw new NoCalc(`edad fuera de la referencia OMS 2007 (${OMS_LO}–${OMS_HI} meses)`);
    const i = Math.floor(m) - OMS_LO, f = m - Math.floor(m);
    if (f === 0 || i + 1 >= t.mes.length) return [t.L[i], t.M[i], t.S[i]];
    return ['L', 'M', 'S'].map(k => t[k][i] + f * (t[k][i + 1] - t[k][i]));
  }
  const omsSD = (L, M, S, k) => M * Math.pow(1 + L * S * k, 1 / L);
  function omsZ(bmi, sx, m) {
    const [L, M, S] = omsLMS(sx, m); let z = (Math.pow(bmi / M, L) - 1) / (L * S);
    if (z > 3) { const a = omsSD(L, M, S, 3), b = omsSD(L, M, S, 2); z = 3 + (bmi - a) / (a - b); }
    else if (z < -3) { const a = omsSD(L, M, S, -3), b = omsSD(L, M, S, -2); z = -3 + (bmi - a) / (b - a); }
    return z;
  }
  // función de error con precisión de doble (Numerical Recipes, erfc de Chebyshev; error < 1,2e-7 relativo)
  function erf(x) { const t = 1 / (1 + 0.5 * Math.abs(x)); const y = t * Math.exp(-x * x - 1.26551223 + t * (1.00002368 + t * (0.37409196 + t * (0.09678418 + t * (-0.18628806 + t * (0.27886807 + t * (-1.13520398 + t * (1.48851587 + t * (-0.82215223 + t * 0.17087277)))))))));
    return x >= 0 ? 1 - y : y - 1; }
  const omsPct = z => 50 * (1 + erf(z / Math.SQRT2));
  function omsCat(z) { return z > 2 ? ['obesidad (> +2 DE)', 'riesgo'] : z > 1 ? ['sobrepeso (> +1 DE)', 'alerta'] : z < -3 ? ['delgadez severa (< −3 DE)', 'riesgo'] : z < -2 ? ['delgadez (< −2 DE)', 'riesgo'] : ['normal (−2 a +1 DE)', 'ok']; }
  function bmiForAge(peso, talla, sx, edad) {
    if (sx !== 'M' && sx !== 'F') throw new NoCalc('falta el sexo');
    if (!isF(edad)) throw new NoCalc('falta la edad (fecha de nacimiento y de evaluación)');
    if (!peso || !talla) throw new NoCalc('faltan la masa corporal o la estatura');
    const m = edad * 12;
    if (m < OMS_LO) throw new NoCalc('menor de 61 meses: corresponde el estándar OMS 2006 (no incorporado)');
    if (m > OMS_HI) throw new NoCalc(`mayor de ${OMS_HI} meses (19 años): fuera de la referencia OMS 2007`);
    const bmi = peso / Math.pow(talla / 100, 2), z = omsZ(bmi, sx, m), c = omsCat(z);
    return { imc: bmi, z, percentil: omsPct(z), meses: m, categoria: c[0], nivel: c[1], referencia: OMS_REF, improbable: Math.abs(z) > 5 };
  }
  const KR_AGES = Array.from({ length: 28 }, (_, i) => 4 + 0.5 * i), IN = 2.54, LB = 0.45359237;
  function krCoef(sx, age) {
    if (age < 4 || age > 17.5) throw new NoCalc('No calculable con Khamis–Roche: edad fuera del rango del método (4,0–17,5 años)');
    const rows = REF.kr[sx];
    for (let i = 0; i < rows.length - 1; i++) { const a = rows[i], b = rows[i + 1];
      if (a[0] <= age && age <= b[0]) { if (age === a[0]) return a.slice(1); if (age === b[0]) return b.slice(1); const f = (age - a[0]) / (b[0] - a[0]); return a.slice(1).map((x, j) => x + f * (b[j + 1] - x)); } }
    return rows[rows.length - 1].slice(1);
  }
  function khamisRoche(talla, peso, madre, padre, sx, age) {
    if (!REF.kr) throw new NoCalc('No calculable con Khamis–Roche: falta la tabla de coeficientes de la fe de erratas de 1995 (pfk/assets/khamis_roche_1995.csv)');
    const falt = [['talla de la madre', madre], ['talla del padre', padre], ['estatura', talla], ['masa corporal', peso]].filter(x => !x[1]).map(x => x[0]);
    if (sx !== 'M' && sx !== 'F') falt.push('sexo'); if (!isF(age)) falt.push('edad');
    if (falt.length) throw new NoCalc('No calculable con Khamis–Roche: falta ' + falt.join(', '));
    const [b0, b1, b2, b3] = krCoef(sx, age), mid = (madre + padre) / 2 / IN, pred = (b0 + b1 * talla / IN + b2 * peso / LB + b3 * mid) * IN;
    return { talla_adulta: pred, pct: 100 * talla / pred, metodo: 'Khamis–Roche, tablas corregidas de 1995' };
  }

  // ---------- perfiles por edad: niños y jóvenes, adulto mayor (port de pfk/perfiles.py) ----------
  const mirwald = (V, sx, a) => { const H = V.talla, W = V.peso, SH = V.sentado, LL = H - SH;
    return sx === 'M' ? -9.236 + 0.0002708 * LL * SH - 0.001663 * a * LL + 0.007216 * a * SH + 0.02292 * (W / H * 100)
      : -9.376 + 0.0001882 * LL * SH + 0.0022 * a * LL + 0.005841 * a * SH - 0.002658 * a * W + 0.07693 * (W / H * 100); };
  const moore = (V, sx, a) => sx === 'M' ? -8.128741 + 0.0070346 * (a * V.sentado) : -7.709133 + 0.0042232 * (a * V.talla);
  const madurez = mo => mo == null ? null : mo < -1 ? ['antes del PHV (pre-PHV)', 'info'] : mo <= 1 ? ['alrededor del PHV (circa-PHV)', 'alerta'] : ['después del PHV (post-PHV)', 'info'];
  const fc = v => v.toFixed(2).replace('.', ',');
  const ictCat = v => v >= 0.5 ? ['≥ 0,5: riesgo cardiometabólico aumentado', 'riesgo'] : ['< 0,5', 'ok'];
  const imcF = V => V.peso / Math.pow(V.talla / 100, 2);
  const leeF = (V, sx, a) => { const L = leeSMM(V, sx, a, ''); return L.ok ? L.smm : null; };
  const LEE_N = ['peso', 'talla', 'brel', 'tri', 'mmed', 'mus_p', 'pan', 'pan_p'];
  const IND = (id, nombre, grupo, unidad, dec, needs, fn, cita, o) => Object.assign({ id, nombre, grupo, unidad, dec, needs, fn, cita, poblacion: '', sexo: 'MF', needsAge: false, edad: null, interpreta: null, nota: '' }, o || {});
  const PERFILES = {
    ninos: { id: 'ninos', nombre: 'Niños y jóvenes', edad: [5, 18],
      descripcion: 'Maduración somática (offset de madurez y edad del PHV), adiposidad con ecuaciones pediátricas y riesgo cardiometabólico. Necesita fecha de nacimiento y talla sentado.',
      indicadores: [
        IND('mo_moore', 'Offset de madurez (Moore et al., 2015)', 'Maduración', 'años', 2, [], moore, 'Moore et al., 2015', { poblacion: 'Niños y niñas canadienses; validación longitudinal.', needsAge: true, edad: [8, 16], interpreta: v => madurez(v),
          nota: 'Años respecto del pico de velocidad de crecimiento (PHV). Error ≈ ±1 año; más precisa cerca del PHV. Niños: edad × talla sentado; niñas: edad × estatura.' }),
        IND('aphv_moore', 'Edad estimada del PHV (Moore)', 'Maduración', 'años', 1, [], (V, sx, a) => a - moore(V, sx, a), 'Moore et al., 2015', { needsAge: true, edad: [8, 16], nota: 'Edad cronológica − offset de madurez.' }),
        IND('mo_mirwald', 'Offset de madurez (Mirwald et al., 2002)', 'Maduración', 'años', 2, ['peso', 'talla', 'sentado'], mirwald, 'Mirwald et al., 2002', { poblacion: 'Estudio longitudinal de Saskatchewan y Leuven.', needsAge: true, edad: [8, 16], interpreta: v => madurez(v),
          nota: 'Error estándar ≈ 0,6 años; sobrestima el offset en quienes maduran temprano y lo subestima en quienes maduran tarde.' }),
        IND('aphv_mirwald', 'Edad estimada del PHV (Mirwald)', 'Maduración', 'años', 1, ['peso', 'talla', 'sentado'], (V, sx, a) => a - mirwald(V, sx, a), 'Mirwald et al., 2002', { needsAge: true, edad: [8, 16], nota: 'Edad cronológica − offset de madurez.' }),
        IND('imc', 'Índice de masa corporal', 'Crecimiento (OMS 2007)', 'kg·m⁻²', 1, ['peso', 'talla'], V => V.peso / Math.pow(V.talla / 100, 2), 'Índice clásico'),
        IND('imc_oms', 'IMC para la edad (puntaje z, OMS 2007)', 'Crecimiento (OMS 2007)', 'z', 2, ['peso', 'talla'], (V, sx, a) => bmiForAge(V.peso, V.talla, sx, a).z, 'OMS 2007 (de Onis et al., 2007)',
          { poblacion: 'Referencia internacional de 5 a 19 años (61–228 meses).', needsAge: true, interpreta: z => { const c = omsCat(z); return [`${c[0]} · percentil ${omsPct(z).toFixed(1).replace('.', ',')}`, c[1]]; },
            nota: 'LMS de las tablas oficiales; más allá de ±3 DE, el método restringido de la OMS. Categoría OMS: > +2 obesidad, > +1 sobrepeso, < −2 delgadez, < −3 delgadez severa. La categoría MINSAL queda pendiente: en la adolescencia usa el estadio de Tanner, que Anthropos no registra.' }),
        IND('talla_adulta', 'Talla adulta predicha (Khamis–Roche, tablas corregidas de 1995)', 'Talla adulta', 'cm', 1, ['talla', 'peso'], (V, sx, a) => khamisRoche(V.talla, V.peso, V.talla_madre, V.talla_padre, sx, a).talla_adulta, 'Khamis y Roche, 1994; 1995',
          { poblacion: 'Niños sanos blancos de EE. UU. (Fels Longitudinal Study), 4 a 17,5 años.', needsAge: true, edad: [4, 17.5],
            nota: 'Usa la estatura y el peso actuales y la talla media de los padres biológicos. Desarrollado en población estadounidense: su precisión puede variar en otras poblaciones.' }),
        IND('pct_talla_adulta', 'Porcentaje de talla adulta predicha alcanzado', 'Talla adulta', '%', 1, ['talla', 'peso'], (V, sx, a) => khamisRoche(V.talla, V.peso, V.talla_madre, V.talla_padre, sx, a).pct, 'Khamis y Roche, 1994; 1995',
          { needsAge: true, edad: [4, 17.5], nota: '100 × estatura actual / talla adulta predicha.' }),
        IND('cor', 'Índice córmico', 'Proporción', '%', 1, ['talla', 'sentado'], V => V.sentado / V.talla * 100, 'Índice clásico', { nota: 'Talla sentado / estatura × 100. Disminuye durante el estirón (las piernas crecen antes).' }),
        IND('slau', '% grasa (Slaughter et al., 1988; tríceps + pantorrilla)', 'Adiposidad', '%', 1, ['tri', 'pan_p'], (V, sx) => { const t = V.tri + V.pan_p; return sx === 'M' ? 0.735 * t + 1.0 : 0.610 * t + 5.1; }, 'Slaughter et al., 1988', { poblacion: 'Niños y adolescentes de 8 a 18 años.', edad: [8, 18], nota: 'Niños: 0,735 · Σ + 1,0; niñas: 0,610 · Σ + 5,1.' }),
        IND('ict', 'Índice cintura/estatura', 'Riesgo cardiometabólico', '', 3, ['cin', 'talla'], V => V.cin / V.talla, 'McCarthy y Ashwell, 2006', { poblacion: 'Niños y adolescentes.', interpreta: ictCat, nota: 'Punto de corte 0,5 («mantén tu cintura en menos de la mitad de tu estatura»).' })] },
    adulto_mayor: { id: 'adulto_mayor', nombre: 'Adulto mayor', edad: [60, 200],
      descripcion: 'Estado nutricional, tamizaje de sarcopenia y riesgo cardiometabólico con medidas de terreno.',
      indicadores: [
        IND('imc', 'IMC del adulto mayor', 'Estado nutricional', 'kg·m⁻²', 1, ['peso', 'talla'], imcF, 'MINSAL Chile; Lipschitz, 1994', { poblacion: 'Personas de 60 años o más.', edad: [60, 200],
          interpreta: v => v < 23 ? ['bajo peso (< 23)', 'riesgo'] : v < 28 ? ['normal (23–27,9)', 'ok'] : v < 32 ? ['sobrepeso (28–31,9)', 'alerta'] : ['obesidad (≥ 32)', 'riesgo'],
          nota: 'Cortes para el adulto mayor (no los del adulto). Lipschitz (1994) usa < 22, 22–27, > 27.' }),
        IND('pan', 'Perímetro de pantorrilla', 'Tamizaje de sarcopenia', 'cm', 1, ['pan'], V => V.pan, 'AWGS 2019 (Chen et al., 2020); MNA (Guigoz et al., 1996)', { poblacion: 'Adultos mayores.',
          interpreta: (v, sx) => { if (v < 31) return ['< 31 cm: riesgo nutricional (MNA) y posible sarcopenia', 'riesgo']; const l = sx === 'M' ? 34 : 33; return v < l ? [`< ${l} cm: posible sarcopenia (AWGS 2019)`, 'alerta'] : [`≥ ${l} cm`, 'ok']; },
          nota: 'Herramienta de búsqueda de casos: un valor bajo indica evaluar fuerza y masa muscular, no diagnostica sarcopenia por sí solo.' }),
        IND('cin', 'Perímetro de cintura', 'Riesgo cardiometabólico', 'cm', 1, ['cin'], V => V.cin, 'FID, 2006; OMS, 2008', { poblacion: 'Adultos; cortes FID para Sudamérica y Centroamérica.',
          interpreta: (v, sx) => { const idf = sx === 'M' ? 90 : 80, who = sx === 'M' ? 102 : 88; return v >= who ? [`≥ ${who} cm: riesgo sustancialmente aumentado (OMS)`, 'riesgo'] : v >= idf ? [`≥ ${idf} cm: obesidad abdominal (FID, Sudamérica)`, 'alerta'] : [`< ${idf} cm`, 'ok']; } }),
        IND('ict', 'Índice cintura/estatura', 'Riesgo cardiometabólico', '', 3, ['cin', 'talla'], V => V.cin / V.talla, 'Ashwell et al., 2012', { interpreta: ictCat }),
        IND('amb_c', 'Área muscular del brazo corregida', 'Masa muscular', 'cm²', 1, ['brel', 'tri'], (V, sx) => Math.pow(V.brel - Math.PI * V.tri / 10, 2) / (4 * Math.PI) - (sx === 'M' ? 10 : 6.5), 'Heymsfield et al., 1982',
          { poblacion: 'Adultos; resta el área ósea (hombres 10 cm², mujeres 6,5 cm²).', nota: 'Interpretar con percentiles de referencia de la población o frente a la evaluación anterior.' }),
        IND('lee', 'Masa muscular esquelética (Lee et al., 2000)', 'Masa muscular', 'kg', 1, LEE_N, leeF, 'Lee et al., 2000', { poblacion: 'Adultos de 20 a 81 años, no obesos.', needsAge: true, edad: [20, 81],
          nota: 'Antropométrica: perímetros de brazo, muslo y pantorrilla corregidos por sus pliegues.' }),
        IND('smi', 'Índice de masa muscular esquelética (Lee / estatura²)', 'Masa muscular', 'kg·m⁻²', 2, LEE_N, (V, sx, a) => { const m = leeF(V, sx, a); return m != null ? m / Math.pow(V.talla / 100, 2) : null; }, 'Janssen et al., 2004 (cortes)',
          { poblacion: 'Cortes derivados con bioimpedancia.', needsAge: true, edad: [60, 81],
            interpreta: (v, sx) => { const sev = sx === 'M' ? 8.50 : 5.75, mod = sx === 'M' ? 10.75 : 6.75; return v <= sev ? [`≤ ${fc(sev)}: compatible con sarcopenia severa`, 'riesgo'] : v <= mod ? [`≤ ${fc(mod)}: compatible con sarcopenia moderada`, 'alerta'] : [`> ${fc(mod)}`, 'ok']; },
            nota: 'Los cortes de Janssen se obtuvieron con masa muscular por bioimpedancia: aplicados a la estimación antropométrica de Lee son orientativos.' })] }
  };
  function perfilPorEdad(edad) { if (!isF(edad)) return null; for (const k in PERFILES) { const p = PERFILES[k]; if (p.edad[0] <= edad && edad < p.edad[1]) return p; } return null; }
  function evaluarPerfil(p, V, sexo, edad) {
    const out = [];
    p.indicadores.forEach(ind => {
      if (sexo && ind.sexo.indexOf(sexo) < 0) return;
      const needs = ind.needs.concat(/_moore$/.test(ind.id) ? (sexo === 'M' ? ['sentado'] : ['talla']) : []);
      const miss = needs.filter((k, i) => needs.indexOf(k) === i && !isF(V[k]));
      if (ind.needsAge && !isF(edad)) miss.push('edad');
      if (!sexo) miss.push('sexo');
      const row = { id: ind.id, nombre: ind.nombre, grupo: ind.grupo, unidad: ind.unidad, dec: ind.dec, cita: ind.cita, poblacion: ind.poblacion, nota: ind.nota, valor: null, categoria: '', nivel: '', alertas: [], faltan: miss, motivo: '' };
      if (!miss.length) {
        let v = null; try { v = ind.fn(V, sexo, edad); } catch (e) { v = null; if (e instanceof NoCalc) row.motivo = e.message; }
        if (v != null && isF(v)) {
          row.valor = v;
          if (ind.interpreta) { const c = ind.interpreta(v, sexo, edad); if (c) { row.categoria = c[0]; row.nivel = c[1]; } }
          if (ind.edad && isF(edad) && !(ind.edad[0] <= edad && edad <= ind.edad[1])) row.alertas.push(`Edad fuera del rango de validación (${ind.edad[0]}–${ind.edad[1]} años).`);
          if (ind.id === 'imc_oms' && Math.abs(v) > 5) row.alertas.push('|z| > 5: valor biológicamente improbable (OMS); revisa peso y estatura.');
          if (ind.id === 'talla_adulta') [['madre', 'Talla de la madre'], ['padre', 'Talla del padre']].forEach(([w, l]) => { if (V['origen_' + w] === 'informada') row.alertas.push(l + ' informada, no medida.'); });
          if ((ind.id === 'lee' || ind.id === 'smi') && isF(V.peso) && imcF(V) >= 30) row.alertas.push('Lee et al. se validó en adultos no obesos (IMC < 30).');
        }
      }
      out.push(row);
    });
    return out;
  }

  // ---------- clasificación de los sujetos (texto libre; igual que pfk/clasificacion.py) ----------
  const clasNorm = t => {
    let s = String(t == null ? '' : t).replace(/[\u2212\u2013\u2010\u2011]/g, '-').normalize('NFKD')
      .replace(/[^\x00-\x7f]/g, '').toLowerCase();
    s = s.replace(/(^|\s)-(?=\d)/g, '$1\u00a7').replace(/[^a-z0-9+\u00a7]+/g, ' ').replace(/\u00a7/g, '-');
    return s.replace(/\s+/g, ' ').trim();
  };
  const clasClean = t => String(t == null ? '' : t).replace(/\s+/g, ' ').trim();
  // items: [{sujeto, valor}] → [{clave, etiqueta, variantes, evaluaciones, sujetos}]
  function clasValores(items) {
    const g = {};
    items.forEach(it => { const v = clasClean(it.valor); if (!v) return; const k = clasNorm(v);
      const d = g[k] || (g[k] = { clave: k, formas: {}, evaluaciones: 0, suj: new Set() });
      d.formas[v] = (d.formas[v] || 0) + 1; d.evaluaciones++; d.suj.add(clasNorm(it.sujeto) || it.id); });
    return Object.values(g).map(d => { const f = Object.entries(d.formas).sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0));
      return { clave: d.clave, etiqueta: f[0][0], variantes: f.map(x => x[0]), evaluaciones: d.evaluaciones, sujetos: d.suj.size }; })
      .sort((a, b) => b.sujetos - a.sujetos || (a.etiqueta.toLowerCase() < b.etiqueta.toLowerCase() ? -1 : a.etiqueta.toLowerCase() > b.etiqueta.toLowerCase() ? 1 : 0));
  }

  // ---------- grupos de referencia (igual que pfk/normas.py) ----------
  const NORM_PCTS = [5, 10, 25, 50, 75, 90, 95], NORM_MIN_PCT = 10, NORM_MIN_OK = 20;
  function normQuantile(xs, p) { const n = xs.length, h = (n - 1) * p / 100, lo = Math.floor(h);
    return lo + 1 >= n ? xs[lo] : xs[lo] + (h - lo) * (xs[lo + 1] - xs[lo]); }
  function normStats(values) {
    const xs = values.filter(x => x != null && isFinite(x)).map(Number).sort((a, b) => a - b), n = xs.length;
    if (!n) return null;
    const m = xs.reduce((a, b) => a + b, 0) / n;
    const de = n > 1 ? Math.sqrt(xs.reduce((a, x) => a + (x - m) ** 2, 0) / (n - 1)) : null;
    let asim = null;
    if (n > 2 && de) { const m2 = xs.reduce((a, x) => a + (x - m) ** 2, 0) / n, m3 = xs.reduce((a, x) => a + (x - m) ** 3, 0) / n;
      asim = m2 > 0 ? (m3 / m2 ** 1.5) * Math.sqrt(n * (n - 1)) / (n - 2) : null; }
    const p = {}; if (n >= NORM_MIN_PCT) NORM_PCTS.forEach(q => { p[String(q)] = normQuantile(xs, q); });
    return { n, media: m, de, min: xs[0], max: xs[n - 1], asim, p };
  }
  function normPasa(it, f) {
    if (f.sexo && it.sexo !== f.sexo) return false;
    const lo = f.edad_min, hi = f.edad_max;
    if (lo != null || hi != null) { if (it.edad == null) return false; const e = Math.floor(it.edad + 1e-9);
      if ((lo != null && e < lo) || (hi != null && e > hi)) return false; }
    for (const [campo, vals] of Object.entries(f.campos || {})) {
      if (!vals || !vals.length) continue;
      const acc = new Set(vals.map(clasNorm)); if (!acc.has(clasNorm((it.campos || {})[campo] || ''))) return false; }
    return true;
  }
  // items: [{id, sujeto, fecha, sexo, edad, campos}] → una evaluación por sujeto (la más reciente o la primera)
  function normSelect(items, f) {
    const best = {}, ultima = (f.sujeto || 'ultima') === 'ultima';
    const cmp = (a, b) => a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : a[1] < b[1] ? -1 : a[1] > b[1] ? 1 : 0;
    items.forEach(it => { if (!normPasa(it, f)) return; const k = clasNorm(it.sujeto) || it.id, key = [it.fecha || '', it.id], cur = best[k];
      if (!cur || (ultima ? cmp(key, cur[0]) > 0 : cmp(key, cur[0]) < 0)) best[k] = [key, it]; });
    return Object.values(best).sort((a, b) => cmp(a[0], b[0])).map(x => x[1]);
  }
  const normEstado = n => n < NORM_MIN_PCT ? 'insuficiente' : n < NORM_MIN_OK ? 'preliminar' : 'ok';

  // comparación de un valor con su grupo (igual que normas.compare_value)
  const NORM_MIN_EMP = 30;
  const NORM_BANDS = [[5, 'muy_bajo', '▼▼', 'muy por debajo del grupo (< P5)'], [25, 'bajo', '▼', 'por debajo del rango central (P5–P25)'],
    [75, 'central', '●', 'en el rango central (P25–P75)'], [95, 'alto', '▲', 'por encima del rango central (P75–P95)'],
    [101, 'muy_alto', '▲▲', 'muy por encima del grupo (> P95)']];
  const NORM_METODO = { empirico: 'empírico (posición en la muestra, n ≥ 30)', tabla: 'interpolado en los percentiles del grupo', normal: 'estimado con la curva normal a partir de z' };
  const normBand = pct => (NORM_BANDS.find(b => pct < b[0]) || NORM_BANDS[NORM_BANDS.length - 1]).slice(1);
  function normPctFromTable(x, p) {
    const pts = Object.entries(p || {}).filter(([, v]) => v != null).map(([k, v]) => [Number(k), v]).sort((a, b) => a[0] - b[0]);
    if (pts.length < 2) return null;
    if (x < pts[0][1]) return ['<', pts[0][0]];
    if (x > pts[pts.length - 1][1]) return ['>', pts[pts.length - 1][0]];
    const eq = pts.filter(q => q[1] === x).map(q => q[0]); if (eq.length) return eq.reduce((a, b) => a + b, 0) / eq.length;
    for (let i = 0; i + 1 < pts.length; i++) { const [q0, v0] = pts[i], [q1, v1] = pts[i + 1]; if (v0 < x && x < v1) return q0 + (x - v0) / (v1 - v0) * (q1 - q0); }
    return null;
  }
  const normPhi = z => 50 * (1 + erf(z / Math.SQRT2));
  function normCompareValue(x, s, raw) {
    const out = { valor: x, media: s.media, de: s.de, n: s.n, z: null, pct: null, pct_txt: '', metodo: null, banda: null, flecha: '', lectura: '', alertas: [] };
    if (x == null) return out;
    if (s.de) out.z = (x - s.media) / s.de;
    raw = (raw || []).filter(v => v != null);
    let pct = null, fuera = null;
    if (raw.length >= NORM_MIN_EMP) { const below = raw.filter(v => v < x).length, eq = raw.filter(v => v === x).length; pct = 100 * (below + 0.5 * eq) / raw.length; out.metodo = 'empirico'; }
    else { const t = normPctFromTable(x, s.p);
      if (Array.isArray(t)) { fuera = t; out.metodo = 'tabla'; } else if (t != null) { pct = t; out.metodo = 'tabla'; }
      else if (out.z != null) { pct = normPhi(out.z); out.metodo = 'normal';
        if (s.asim != null && Math.abs(s.asim) > 1) out.alertas.push('distribución asimétrica en el grupo: el percentil estimado con la curva normal puede no ser exacto'); } }
    if (fuera) { const [sign, q] = fuera; out.pct_txt = sign === '<' ? `< P${q}` : `> P${q}`;
      const code = sign === '<' && q <= 5 ? 'muy_bajo' : sign === '<' ? 'bajo' : q >= 95 ? 'muy_alto' : 'alto';
      const b = NORM_BANDS.find(b => b[1] === code); out.banda = b[1]; out.flecha = b[2]; out.lectura = b[3]; }
    else if (pct != null) { pct = Math.min(Math.max(pct, 0), 100); out.pct = pct;
      out.pct_txt = pct >= 1 && pct <= 99 ? `P${Math.round(pct)}` : (pct < 1 ? '< P1' : '> P99');
      [out.banda, out.flecha, out.lectura] = normBand(pct); }
    if (s.n && s.n < NORM_MIN_OK) out.alertas.push(`grupo pequeño (n = ${s.n}): referencia preliminar`);
    return out;
  }

  // deportograma: puntos del radar (igual que normas.radar_points)
  const NORM_RADAR_Z = 3;
  const radNum = (v, d) => v.toFixed(d).replace('.', ',').replace('-', '−');
  function radarPoints(rows, escala, invertir) {
    const inv = new Set(invertir || []), pts = [], omit = [];
    rows.forEach(r => { const k = r.key, d = r.dec == null ? 1 : r.dec, val = radNum(r.valor, d) + (r.unidad ? ' ' + r.unidad : '');
      if (escala === 'z') {
        if (r.z == null) { omit.push(r.nombre); return; }
        const z = inv.has(k) ? -r.z : r.z, rr = Math.max(-NORM_RADAR_Z, Math.min(NORM_RADAR_Z, z));
        pts.push({ key: k, nombre: r.nombre, r: rr, recortado: rr !== z, invertido: inv.has(k), texto: `${val} · z ${r.z > 0 ? '+' : ''}${radNum(r.z, 2)}` });
      } else {
        let p = r.pct, fuera = false;
        if (p == null) { const t = r.pct_txt || ''; if (t.startsWith('< P') || t.startsWith('> P')) { p = parseFloat(t.slice(3)); fuera = true; } else { omit.push(r.nombre); return; } }
        pts.push({ key: k, nombre: r.nombre, r: inv.has(k) ? 100 - p : p, recortado: fuera, invertido: inv.has(k), texto: `${val} · ${r.pct_txt || ''}` });
      } });
    return [pts, omit];
  }

  return { radarPoints, NORM_BANDS, NORM_METODO, normBand, normPctFromTable, normCompareValue, NORM_PCTS, NORM_MIN_PCT, NORM_MIN_OK, normQuantile, normStats, normSelect, normEstado, clasNorm, clasClean, clasValores, REF, NoCalc, bmiForAge, omsZ, omsPct, khamisRoche, krCoef, PERFILES, perfilPorEdad, evaluarPerfil, SITES, siteChanges, METRICS, outcomes, propagate, temTable, tracking, typicalError, analyzeStudy, chi2q, MIN_N, GOOD_N, validate, Z95, GROUPS, VAR, TOL, finalValue, replicate, temGroup, ageOf, bsa, kerr, somatotype, somaFrom, classify, sdd, sad, phantom, twoComp, EQS, leeSMM, fourComp, indices, siri, brozek, isF, KERR_NEEDS, SOMA_NEEDS };
})();



if (typeof module !== 'undefined') module.exports = ANTRO;
