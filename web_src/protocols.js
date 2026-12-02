// Protocolos a medida (port de pfk/protocols.py): qué variables se miden y qué análisis quedan disponibles.
var PROTO = (function () {
  'use strict';
  var A = ANTRO;
  var S6 = ['tri', 'sub', 'supra', 'abd', 'mus_p', 'pan_p'];
  var S8 = ['tri', 'sub', 'bic', 'cres', 'supra', 'abd', 'mus_p', 'pan_p'];
  var MAP_SITES = ['tri', 'sub', 'bic', 'cres', 'supra', 'abd', 'mus_p', 'pan_p', 'cue', 'brel', 'bflex', 'ant', 'mun', 'tor', 'cin', 'cad', 'mmax', 'mmed', 'pan', 'tob'];
  var ALL = [];
  A.GROUPS.forEach(function (g) { g.vars.forEach(function (v) { ALL.push(v[0]); }); });
  var PH_KEYS = ALL.filter(function (k) { return A.VAR[k].ph; });
  var uniq = function (a) { return a.filter(function (x, i) { return a.indexOf(x) === i; }); };

  var ANALYSES = [
    { id: 'imc', name: 'Índice de masa corporal (IMC)', family: 'Salud y tamaño', needs: ['peso', 'talla'], section: 'indices' },
    { id: 'cin', name: 'Perímetro de cintura', family: 'Salud y tamaño', needs: ['cin'], section: 'indices' },
    { id: 'ict', name: 'Índice cintura/estatura', family: 'Salud y tamaño', needs: ['cin', 'talla'], section: 'indices' },
    { id: 'icc', name: 'Índice cintura/cadera', family: 'Salud y tamaño', needs: ['cin', 'cad'], section: 'indices' },
    { id: 's6', name: 'Σ 6 pliegues', family: 'Adiposidad', needs: S6, section: 'indices' },
    { id: 's8', name: 'Σ 8 pliegues', family: 'Adiposidad', needs: S8, section: 'indices' }
  ];
  A.EQS.forEach(function (q) {
    if (q.id === 'dwg') return;
    ANALYSES.push({ id: 'eq_' + q.id, name: '% grasa · ' + q.name, family: 'Adiposidad',
      needs: uniq(q.sites({ sup: 'cres' }).concat(['peso'])), sex: q.sex, needsAge: q.id === 'jpF', section: 'ecuaciones' });
  });
  ANALYSES.push(
    { id: 'kerr', name: 'Fraccionamiento en 5 componentes (Kerr, 1988)', family: 'Composición corporal', needs: A.KERR_NEEDS.slice(), section: 'kerr' },
    { id: 'lee', name: 'Masa muscular esquelética (Lee et al., 2000)', family: 'Composición corporal', needs: ['peso', 'talla', 'brel', 'tri', 'mmed', 'mus_p', 'pan', 'pan_p'], needsAge: true, section: 'otros' },
    { id: '4c', name: '4 componentes (De Rose y Guimarães, 1980)', family: 'Composición corporal', needs: ['peso', 'talla', 'bie', 'fem', 'tri', 'sub', 'cres', 'abd'], section: 'otros' },
    { id: 'amb', name: 'Área muscular del brazo', family: 'Composición corporal', needs: ['brel', 'tri'], section: 'indices' },
    { id: 'soma', name: 'Somatotipo de Heath-Carter', family: 'Forma y proporción', needs: A.SOMA_NEEDS.slice(), section: 'soma' },
    { id: 'phantom', name: 'Proporcionalidad Phantom', family: 'Forma y proporción', needs: ['talla'], minAny: PH_KEYS, minCount: 10, section: 'phantom' },
    { id: 'cor', name: 'Índice córmico', family: 'Forma y proporción', needs: ['sentado', 'talla'], section: 'indices' },
    { id: 'env', name: 'Envergadura relativa', family: 'Forma y proporción', needs: ['env', 'talla'], section: 'indices' },
    { id: 'braq', name: 'Índice braquial', family: 'Forma y proporción', needs: ['rad', 'acr'], section: 'indices' },
    { id: 'aci', name: 'Índice acromio-ilíaco', family: 'Forma y proporción', needs: ['biil', 'biac'], section: 'indices' },
    { id: 'madurez', name: 'Maduración somática: offset de madurez y edad del PHV (Mirwald, 2002; Moore, 2015)', family: 'Perfil por edad', needs: ['peso', 'talla', 'sentado'], needsAge: true, section: 'perfil' },
    { id: 'am_tamizaje', name: 'Adulto mayor: IMC, perímetro de pantorrilla y cintura', family: 'Perfil por edad', needs: ['peso', 'talla', 'pan', 'cin'], section: 'perfil' }
  );
  var BY = {}; ANALYSES.forEach(function (a) { BY[a.id] = a; });

  var SECTIONS_IND = { perfil: 'Perfil por edad (niños y jóvenes / adulto mayor)', kerr: 'Fraccionamiento en 5 componentes', indices: 'Índices', ecuaciones: 'Ecuaciones de % de grasa',
    otros: 'Otros modelos (Lee, 4 componentes)', soma: 'Somatotipo', phantom: 'Proporcionalidad Phantom', medidas: 'Medidas y ETM' };
  var SECTIONS_CMP = { resumen: 'Resumen de cambios', crecimiento: 'Crecimiento: IMC para la edad (OMS 2007)', mapa: 'Mapa corporal de pliegues y perímetros', paneles: 'Seguimiento por variable', kerr: 'Composición en 5 componentes',
    pliegues: 'Pliegues sitio por sitio', soma: 'Somatotipo', phantom: 'Proporcionalidad Phantom', etm: 'ETM usado' };

  // 'ok' | 'parcial' | 'no' | 'sexo', y lo que falta
  function status(a, vars, sex) {
    var vs = {}; vars.forEach(function (k) { vs[k] = 1; });
    if (sex && (a.sex || 'MF').indexOf(sex) < 0) return { st: 'sexo', miss: [] };
    var miss = a.needs.filter(function (k) { return !vs[k]; });
    var some = a.needs.some(function (k) { return vs[k]; });
    if (a.minAny) {
      var have = a.minAny.filter(function (k) { return vs[k]; }).length;
      if (have > 0) some = true;
      if (have < a.minCount) miss.push('(≥ ' + a.minCount + ' variables Phantom; hay ' + have + ')');
    }
    if (!miss.length) return { st: 'ok', miss: [] };
    return { st: some ? 'parcial' : 'no', miss: miss };
  }
  function available(vars, sex) { return ANALYSES.filter(function (a) { return status(a, vars, sex).st === 'ok'; }).map(function (a) { return a.id; }); }
  function varsFor(ids) {
    var need = {}; ids.forEach(function (i) { BY[i].needs.forEach(function (k) { need[k] = 1; }); });
    return ALL.filter(function (k) { return need[k]; });
  }
  function sectionsFor(vars, sex, kind) {
    var av = available(vars, sex), s = {};
    if (kind === 'cmp') {
      s.resumen = s.paneles = s.etm = 1;
      if (av.indexOf('kerr') >= 0) s.kerr = 1;
      if (vars.some(function (k) { return S8.indexOf(k) >= 0; })) s.pliegues = 1;
      if (vars.some(function (k) { return MAP_SITES.indexOf(k) >= 0; })) s.mapa = 1;
      if (vars.indexOf('peso') >= 0 && vars.indexOf('talla') >= 0) s.crecimiento = 1;
      if (av.indexOf('soma') >= 0) s.soma = 1;
      if (av.indexOf('phantom') >= 0) s.phantom = 1;
      return Object.keys(SECTIONS_CMP).filter(function (k) { return s[k]; });
    }
    av.forEach(function (i) { s[BY[i].section] = 1; });
    s.medidas = 1;
    if ((vars.indexOf('peso') >= 0 && vars.indexOf('talla') >= 0) || vars.indexOf('cin') >= 0 || vars.indexOf('pan') >= 0) s.perfil = 1;
    return Object.keys(SECTIONS_IND).filter(function (k) { return s[k]; });
  }
  // minutos orientativos: preparación + marcaje + lectura de cada réplica (masa una sola vez)
  var SEC_MEASURE = { bas: 25, pl: 20, pe: 15, di: 15, lo: 25 }, SEC_MARK = { bas: 0, pl: 20, pe: 5, di: 5, lo: 25 };
  function minutes(vars, reps) {
    var t = 180;
    vars.forEach(function (k) { var g = A.VAR[k].group; t += SEC_MARK[g] + SEC_MEASURE[g] * (k === 'peso' ? 1 : reps); });
    return t / 60;
  }
  var RESTRICTED = ['peso', 'talla', 'sentado'].concat(S8, ['brel', 'bflex', 'cin', 'cad', 'pan', 'hum', 'fem']);
  var inOrder = function (list) { return ALL.filter(function (k) { return list.indexOf(k) >= 0; }); };
  var BUILTIN = [
    { id: 'completo', name: 'Perfil completo ISAK', vars: ALL.slice(), reps: 2, builtin: true,
      description: 'Todas las variables: Kerr, somatotipo, Phantom completo, ecuaciones e índices.' },
    { id: 'restringido', name: 'Perfil restringido ISAK', vars: inOrder(RESTRICTED), reps: 2, builtin: true,
      description: 'Básicas, 8 pliegues, 5 perímetros y 2 diámetros. Somatotipo, Σ pliegues, ecuaciones e índices de salud.' },
    { id: 'tamizaje', name: 'Tamizaje: % grasa, IMC, cintura y somatotipo', vars: varsFor(['imc', 'ict', 'icc', 'eq_yuhC', 'soma']), reps: 2, builtin: true,
      sectionsInd: ['indices', 'ecuaciones', 'soma', 'medidas'], sectionsCmp: ['resumen', 'mapa', 'paneles', 'pliegues', 'soma', 'etm'],
      description: 'Para evaluados alejados de la referencia Phantom o con poco tiempo: sin Kerr ni Phantom.' },
    { id: 'somatotipo', name: 'Somatotipo de Heath-Carter', vars: varsFor(['soma']), reps: 2, builtin: true,
      description: 'Las 10 variables del somatotipo antropométrico.' },
    { id: 'kerr', name: 'Fraccionamiento de Kerr (5 componentes)', vars: varsFor(['kerr']), reps: 2, builtin: true,
      description: 'Las 22 variables que pide el modelo de 5 componentes.' },
    { id: 'deportista', name: 'Seguimiento de deportista (Kerr + somatotipo + Σ8)', vars: varsFor(['kerr', 'soma', 's8', 'ict']), reps: 2, builtin: true,
      description: 'Composición en 5 componentes, somatotipo y Σ 8 pliegues para el seguimiento.' },
    { id: 'ninos', name: 'Niños y jóvenes: maduración, adiposidad y somatotipo', perfil: 'ninos', reps: 2, builtin: true,
      vars: inOrder(['peso', 'talla', 'sentado', 'tri', 'sub', 'supra', 'abd', 'mus_p', 'pan_p', 'brel', 'bflex', 'cin', 'pan', 'hum', 'fem']),
      sectionsInd: ['perfil', 'indices', 'ecuaciones', 'soma', 'medidas'], sectionsCmp: ['resumen', 'crecimiento', 'mapa', 'paneles', 'pliegues', 'soma', 'etm'],
      description: 'Offset de madurez y edad del PHV (Mirwald; Moore), % grasa pediátrico (Slaughter), cintura/estatura, Σ pliegues y somatotipo. Registra la fecha de nacimiento.' },
    { id: 'adulto_mayor', name: 'Adulto mayor: estado nutricional y tamizaje de sarcopenia', perfil: 'adulto_mayor', reps: 2, builtin: true,
      vars: inOrder(['peso', 'talla', 'tri', 'sub', 'brel', 'cin', 'cad', 'mmed', 'mus_p', 'pan', 'pan_p']),
      sectionsInd: ['perfil', 'indices', 'otros', 'medidas'], sectionsCmp: ['resumen', 'mapa', 'paneles', 'etm'],
      description: 'IMC del adulto mayor, perímetro de pantorrilla (AWGS 2019, MNA), cintura (FID/OMS), área muscular del brazo y masa muscular esquelética (Lee) con su índice.' }
  ];
  function reportSections(p, sex, kind) {
    var av = sectionsFor(p.vars, sex, kind), ch = kind === 'cmp' ? p.sectionsCmp : p.sectionsInd;
    return ch && ch.length ? av.filter(function (s) { return ch.indexOf(s) >= 0; }) : av;
  }
  // protocolo integrado más pequeño que contiene lo medido (para PFK importadas)
  function infer(vars) {
    var c = BUILTIN.filter(function (p) { return !p.perfil && vars.every(function (k) { return p.vars.indexOf(k) >= 0; }); });
    c.sort(function (a, b) { return a.vars.length - b.vars.length; });
    return c[0] || BUILTIN[0];
  }
  return { ANALYSES: ANALYSES, BY: BY, BUILTIN: BUILTIN, SECTIONS_IND: SECTIONS_IND, SECTIONS_CMP: SECTIONS_CMP, S6: S6, S8: S8,
    status: status, available: available, varsFor: varsFor, sectionsFor: sectionsFor, minutes: minutes, reportSections: reportSections, infer: infer };
})();
if (typeof module !== 'undefined') module.exports = PROTO;
