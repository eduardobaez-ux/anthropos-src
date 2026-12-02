// Ejecuta el motor de Anthropos web (web_src/engine.js) sobre los casos recibidos por stdin.
const A = require('../../web_src/engine.js');
let buf = '';
process.stdin.on('data', d => buf += d).on('end', () => {
  const cases = JSON.parse(buf);
  process.stdout.write(JSON.stringify(cases.map(c => {
    const K = A.kerr(c.V, c.sexo, c.edad, { ajustar: c.ajustar });
    return { I: A.indices(c.V, K, null).map(r => ({ k: r.k, v: r.v })), O: A.outcomes(c.V, c.sexo, c.edad, c.ajustar) };
  })));
});
