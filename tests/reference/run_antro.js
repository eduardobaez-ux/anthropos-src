// Lee casos JSON por stdin y devuelve los resultados del motor JS original.
const A = require('./antro.js');
let buf = '';
process.stdin.on('data', d => buf += d).on('end', () => {
  const cases = JSON.parse(buf);
  const out = cases.map(c => {
    const K = A.kerr(c.V, c.sexo, c.edad, { ajustar: c.ajustar });
    const S = A.somatotype(c.V);
    return {
      K: K.ok ? { comp: K.comp.map(x => ({ k: x.k, kg: x.kg, z: x.z, pctPeso: x.pctPeso })), est: K.est, difPct: K.difPct, bsa: K.bsa } : { ok: false },
      S: S.ok ? { endo: S.endo, meso: S.meso, ecto: S.ecto, X: S.X, Y: S.Y, cls: S.cls } : { ok: false },
      P: A.phantom(c.V).rows ? A.phantom(c.V).rows.map(r => ({ key: r.key, z: r.z })) : [],
      I: A.indices(c.V, K, S).map(r => ({ k: r.k, v: r.v })),
      Q: A.twoComp(c.V, { sexo: c.sexo, edad: c.edad, pop: c.pop, sup: c.sup, conv: c.conv }).map(r => ({ id: r.id, pct: r.pct ?? null, status: r.status, alerts: r.alerts })),
      L: (() => { const l = A.leeSMM(c.V, c.sexo, c.edad, c.etnia); return l.ok ? { smm: l.smm } : { ok: false }; })(),
      F: (() => { const f = A.fourComp(c.V, c.sexo, c.sup); return f.ok ? { musc: f.musc, osea: f.osea } : { ok: false }; })(),
      R: Object.fromEntries(Object.entries(c.M).map(([k, m]) => [k, A.replicate(m, 5)])),
      T: c.T.map(rows => A.temGroup(rows)),
    };
  });
  process.stdout.write(JSON.stringify(out));
});
