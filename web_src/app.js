
const FONTCSS=document.getElementById("fontcss").textContent;
const APP_VERSION='1.0.0';
const HOWTOCITE=`Báez San Martín, E. (2026). Anthropos: software de cineantropometría (versión web ${APP_VERSION}) [Software]. Laboratorio de Fisiología del Ejercicio, Universidad de Playa Ancha.`;
(function(){
'use strict';
const A=ANTRO, $=id=>document.getElementById(id), isF=A.isF;
if(window.ANTHROPOS_REF){ A.REF.oms=window.ANTHROPOS_REF.oms||null; A.REF.kr=window.ANTHROPOS_REF.kr||null; }   // OMS 2007 y Khamis–Roche
const fmt=(v,d=1)=>(v!=null&&isFinite(v)? v.toFixed(d).replace('.',',') : '–');
const sg=(v,d=1)=>{ if(v==null||!isFinite(v)) return '–'; const r=+v.toFixed(d); return r===0? fmt(0,d) : (r>0?'+':'')+fmt(r,d); };
const num=v=>{ if(v==null) return null; if(typeof v==='number') return isFinite(v)? v : null; const s=String(v).trim().replace(/\s/g,''); if(!s) return null; const n=parseFloat(s.replace(',','.')); return isFinite(n)? n : null; };
const esc=t=>String(t==null?'':t).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const ALLV=[]; A.GROUPS.forEach(g=>g.vars.forEach(v=>ALLV.push(v[0])));
const DEC=k=>A.VAR[k].unit==='mm'||k==='peso'||A.VAR[k].unit==='cm'? 1 : 1;

// ---------- estado ----------
let M={};               // M[clave] = [m1,m2,m3]
let COMPS=[];           // comparaciones de somatotipo {name,endo,meso,ecto}
let PREV=null;          // evaluación anterior {label, V, sexo, edad}
let ETM={};             // ETM[grupo] = {n,k,data:[sujeto][variable][medida]}
let R=null;             // resultados
const INFO=['iNombre','iSexo','iNac','iFecha','iEdad','iAct','iPop','iEtnia','iEval','iNivel','iEquipo','iProt','iTMadre','iTMadreO','iTPadre','iTPadreO'];
let PARSE_WARN=[];      // avisos de la lectura del archivo (fecha, etiquetas)
const tolOf=k=>A.TOL[$('tol').value][A.VAR[k].tol];
function setMsg(t,warn){ const m=$('loadMsg'); m.textContent=t; m.classList.toggle('warn',!!warn); }

// ---------- tabla de medidas ----------
function buildMeasureTable(){
  const tb=$('mTable').tBodies[0]; let h='';
  A.GROUPS.forEach(g=>{ h+=`<tr class="grp"><td colspan="9">${g.name}</td></tr>`;
    g.vars.forEach(([k,name,unit])=>{ h+=`<tr data-r="${k}"><td>${name}</td><td class="u">${unit}</td>`+[0,1,2].map(i=>`<td><input type="number" step="0.1" inputmode="decimal" data-k="${k}" data-i="${i}" aria-label="${name} medida ${i+1}"></td>`).join('')+`<td class="num" data-c="f"></td><td class="num" data-c="d"></td><td class="num" data-c="t"></td><td data-c="s"></td></tr>`; }); });
  tb.innerHTML=h; fillMeasureInputs();
}
function fillMeasureInputs(){ $('mTable').querySelectorAll('input[data-k]').forEach(inp=>{ const v=(M[inp.dataset.k]||[])[+inp.dataset.i]; inp.value= isF(v)? +v.toFixed(2) : ''; }); updateMeasureRows(); }
function updateMeasureRows(){
  const tb=$('mTable').tBodies[0];
  ALLV.forEach(k=>{ const tr=tb.querySelector(`tr[data-r="${k}"]`); if(!tr) return; const m=M[k]||[], tol=tolOf(k), r=A.replicate([m[0],m[1],m[2]],tol);
    tr.querySelector('[data-c="f"]').textContent= r.final!=null? fmt(r.final,k==='peso'?2:1) : '';
    const dc=tr.querySelector('[data-c="d"]'); dc.innerHTML= r.diffPct!=null? `<span class="${r.diffPct>tol?'bad':''}">${fmt(r.diffPct,tol<2?2:1)} %</span>` : '';
    const tc=tr.querySelector('[data-c="t"]'); tc.innerHTML= r.temPct!=null? `<span class="${r.temPct>tol?'bad':''}">${fmt(r.temPct,2)}</span>` : '';
    const m3=tr.querySelector('input[data-i="2"]'); m3.classList.toggle('need',r.needThird);
    tr.querySelector('[data-c="s"]').innerHTML= r.final==null? '' : r.needThird? '<span class="chip warn">tomar 3.ª medida</span>' : r.temPct!=null&&r.temPct>tol? '<span class="chip warn">ETM alto</span>' : r.n>=2? '<span class="chip ok">ok</span>' : '<span class="chip na">1 medida</span>'; });
  // resumen por grupo
  $('gTable').tBodies[0].innerHTML=A.GROUPS.map(g=>{ const rs=g.vars.map(v=>({k:v[0],r:A.replicate(M[v[0]]||[],tolOf(v[0]))})).filter(x=>x.r.temPct!=null);
    const tol=A.TOL[$('tol').value][g.tol], mx=rs.length? Math.max(...rs.map(x=>x.r.temPct)) : null, mu=rs.length? rs.reduce((s,x)=>s+x.r.temPct,0)/rs.length : null;
    const nThird=g.vars.filter(v=>A.replicate(M[v[0]]||[],tolOf(v[0])).needThird).length, nOut=rs.filter(x=>x.r.temPct>tol).length;
    return `<tr><td>${g.name}</td><td class="num">${rs.length} / ${g.vars.length}</td><td class="num">${mu!=null?fmt(mu,2)+' %':'–'}</td><td class="num">${mx!=null?fmt(mx,2)+' %':'–'}</td><td class="num">≤ ${fmt(tol,1)} %</td><td class="num${nOut?' bad':''}">${nOut}</td><td class="num${nThird?' bad':''}">${nThird}</td></tr>`; }).join('');
}
$('mTable').addEventListener('input',e=>{ const t=e.target; if(!t.dataset.k) return; const a=M[t.dataset.k]||(M[t.dataset.k]=[null,null,null]); a[+t.dataset.i]=num(t.value); updateMeasureRows(); schedule(); });
$('mTable').addEventListener('keydown',e=>{ const t=e.target; if(e.key!=='Enter'||!t.dataset.k) return; e.preventDefault();
  const ins=[...$('mTable').querySelectorAll('input[data-k]')].filter(x=>x.offsetParent!==null), i=+t.dataset.i, col=ins.filter(x=>+x.dataset.i===i), p=col.indexOf(t);
  if($('byCol').checked){ const nx=col[p+1]||ins.filter(x=>+x.dataset.i===(i+1)%3)[0]; nx&&nx.focus(); } else { const idx=ins.indexOf(t); ins[idx+1]&&ins[idx+1].focus(); } });
$('tol').addEventListener('change',()=>{ updateMeasureRows(); renderETM(); schedule(); });

// ---------- datos del evaluado ----------
const dateOf=s=>{ if(!s) return null; const d=new Date(s+'T12:00:00'); return isNaN(d)? null : d; };
function syncAge(){ const a=A.ageOf(dateOf($('iNac').value),dateOf($('iFecha').value)); if(a!=null) $('iEdad').value=a.toFixed(1); }
['iNac','iFecha'].forEach(id=>$(id).addEventListener('change',()=>{ syncAge(); schedule(); }));
INFO.forEach(id=>$(id).addEventListener(id==='iNac'||id==='iFecha'?'change':'input',schedule));
['iSexo','iPop','iEtnia','iNivel','iTMadre','iTMadreO','iTPadre','iTPadreO'].forEach(id=>$(id).addEventListener('change',schedule));
$('iSexo').addEventListener('change',()=>renderProt());
const getInfo=()=>Object.assign(Object.fromEntries(INFO.map(id=>[id,$(id).value])),{clas:clasInputs()});
function setInfo(o){ INFO.forEach(id=>{ if(o[id]!=null) $(id).value=o[id]; }); renderClasForm(Object.assign({},o.clas||{})); }

// ---------- lectura de la PFK (.xlsx) ----------
// Las filas se identifican por la etiqueta de la columna A (las versiones de la PFK cambian el orden).
const normL=t=>String(t==null?'':t).normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
const PFK_SEC={pliegues:{'triceps':'tri','subescapular':'sub','biceps':'bic','cresta iliaca':'cres','supraespinal':'supra','abdominal':'abd','muslo frontal':'mus_p','pantorrilla':'pan_p','pantorrilla medial':'pan_p'},
  perimetros:{'cabeza':'cab','cuello':'cue','brazo relajado':'brel','brazo flex tension':'bflex','antebrazo max':'ant','muneca':'mun','torax mesoesternal':'tor','cintura minimo':'cin','cadera maximo':'cad','muslo medio':'mmed','pantorrilla':'pan','tobillo':'tob','muslo':'mmax'},
  diametros:{'biacromial':'biac','torax transverso':'tort','torax anteropost':'torap','biiliocrestideo':'biil','humeral biepicond':'hum','femoral biepicond':'fem','muneca biestiloidea':'bie','tobillo bimaleolar':'bim','tobillo':'bim'},
  longitudes:{'acromial radial':'acr','radial estiloidea':'rad','med estil dactilar':'dac','ilioespinal':'ilio','trocanterea':'troc','trocant tibial lat':'trtib','tibial lateral':'tibl','tibial med maleolar med':'tibm','pie':'pie'}};
const PFK_BASL={'peso kg':'peso','talla cm':'talla','talla sentado cm':'sentado','envergadura cm':'env'};
function loadScript(src){ return new Promise((res,rej)=>{ const sc=document.createElement('script'); sc.src=src; sc.onload=res; sc.onerror=()=>rej(new Error('no se pudo cargar '+src)); document.head.appendChild(sc); }); }
const ymd=d=>{ if(!(d instanceof Date)||isNaN(d)) return ''; const t=new Date(d.getTime()+12*3600e3); return t.getUTCFullYear()+'-'+String(t.getUTCMonth()+1).padStart(2,'0')+'-'+String(t.getUTCDate()).padStart(2,'0'); };
const isoYMD=(y,mo,d)=>{ const t=new Date(Date.UTC(y,mo-1,d)); return t.getUTCMonth()===mo-1&&t.getUTCDate()===d? y+'-'+String(mo).padStart(2,'0')+'-'+String(d).padStart(2,'0') : ''; };
function dateFromName(name){ const m=String(name||'').match(/(\d{1,2})[-_.](\d{1,2})[-_.](\d{2,4})(?!.*\d{1,2}[-_.]\d{1,2}[-_.]\d{2,4})/); if(!m) return ''; let y=+m[3]; if(y<100) y+=2000; return isoYMD(y,+m[2],+m[1]); }
const xdate=v=>{ if(typeof v==='number'&&v>20000&&v<80000&&window.XLSX&&XLSX.SSF){ const d=XLSX.SSF.parse_date_code(v); return d? d.y+'-'+String(d.m).padStart(2,'0')+'-'+String(d.d).padStart(2,'0') : ''; } return v instanceof Date? ymd(v) : ''; };
const parseDate=v=>{ if(typeof v==='number'||v instanceof Date) return xdate(v); const t=String(v||'').trim(); let m=t.match(/^(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})$/); if(m){ let y=+m[3]; if(y<100) y+=2000; return isoYMD(y,+m[2],+m[1]); } m=t.match(/^(\d{4})-(\d{2})-(\d{2})/); return m? m[0] : ''; };
// planilla de registro de Anthropos (la misma que genera la versión de escritorio)
const TPL_MARK='PFK-REGISTRO v1', TPL_HEAD=[['Nombre o código','iNombre'],['Sexo (F/M)','iSexo'],['Fecha de nacimiento','iNac'],['Fecha de evaluación','iFecha'],['Deporte o actividad','iAct'],['Antropometrista','iEval'],['Nivel ISAK','iNivel']], TPL_ROW=13;
function readTemplate(wb,fname){
  const ws=wb.Sheets['Registro'], c=a=>{ const x=ws[a]; return x? x.v : null; }, warn=[];
  const info={iProt:String(c('B1')||'')};
  TPL_HEAD.forEach(([l,id],i)=>{ const v=c('C'+(4+i)); info[id]= id==='iNac'||id==='iFecha'? parseDate(v) : id==='iSexo'? (String(v||'').trim().toUpperCase().charAt(0).replace(/[^FM]/,'')) : String(v==null?'':v).trim(); });
  const Mx={}; for(let r=TPL_ROW;r<=TPL_ROW+80;r++){ const k=c('A'+r); if(!A.VAR[k]) continue; const m=['D','E','F'].map(col=>{ const v=num(c(col+r)); return v!=null&&v>0? v : null; }); if(m.some(x=>x!=null)) Mx[k]=m; }
  if(!info.iFecha) warn.push('La planilla no tiene fecha de evaluación.');
  return {M:Mx,info,warn};
}
async function parsePFK(buf,fname){
  if(!window.XLSX) throw new Error('no está disponible el lector de Excel');
  const wb=XLSX.read(buf,{type:'array',cellDates:false});
  if(wb.Sheets['Registro']&&String((wb.Sheets['Registro'].A1||{}).v||'').indexOf('PFK-REGISTRO')===0) return readTemplate(wb,fname);
  const ws=wb.Sheets['Hoja1']||wb.Sheets[wb.SheetNames[0]];
  const cell=a=>{ const c=ws[a]; return c? c.v : null; };
  const t=normL(cell('A4'))+' '+normL(cell('A77'));
  if(t.indexOf('fraccionamiento')<0) throw new Error('el archivo no parece una PFK (no encuentro el título en la Hoja1)');
  const Mx={}, warn=[], info={};
  for(let r=1;r<=16;r++){ const lab=normL(cell('A'+r)), b=cell('B'+r);
    if(lab==='cliente') info.iNombre=String(b||'').trim();
    else if(lab.indexOf('fecha de evaluacion')===0) info.iFecha=xdate(b);
    else if(lab==='actividad') info.iAct=String(b||'').trim();
    else if(lab==='sexo'){ const sx=normL(b); info.iSexo=/^m/.test(sx)?'M':/^f/.test(sx)?'F':''; }
    else if(lab==='edad'){ if(xdate(b)) info.iNac=xdate(b); else { if(num(b)!=null) info.iEdad=String(num(b)); const e=xdate(cell('E'+r)); if(e) info.iNac=e; } }
    else if(PFK_BASL[lab]){ const v=num(b); Mx[PFK_BASL[lab]]=[v!=null&&v>0?v:null,null,null]; } }
  let sec=null;
  for(let r=17;r<=75;r++){ const raw=cell('A'+r), lab=normL(raw); if(!lab) continue;
    if(PFK_SEC[lab]){ sec=lab; continue; } if(lab.indexOf('metodos')===0) break; if(!sec||lab==='puno') continue;
    const k=PFK_SEC[sec][lab]; if(!k){ warn.push(`Fila ${r}: etiqueta «${raw}» no reconocida; se ignora.`); continue; }
    if(Mx[k]&&Mx[k].some(x=>x!=null)) continue;
    Mx[k]=['B','C','D'].map(c=>{ const v=num(cell(c+r)); return v!=null&&v>0? v : null; }); }
  for(let r=64;r<=75;r++){ const lab=normL(cell('A'+r)), b=cell('B'+r);
    if(lab==='antropometrista') info.iEval=String(b||'').trim(); else if(lab==='nivel isak') info.iNivel=String(b||'').replace(/\D/g,'').slice(0,1); }
  info.iEquipo=[64,65,66,67,68,69,70,71].map(r=>['balanza','calibres y segmometros','plicometro','cinta'].indexOf(normL(cell('A'+r)))>=0? cell('B'+r) : null).filter(Boolean).join(', ');
  const fd=dateFromName(fname);
  if(!info.iFecha&&fd){ info.iFecha=fd; warn.push(`Sin fecha de evaluación en la planilla; se usa la del nombre del archivo (${fdate(fd)}).`); }
  else if(info.iFecha&&fd&&info.iFecha!==fd){ warn.push(`La fecha de la planilla (${fdate(info.iFecha)}) no coincide con la del nombre del archivo (${fdate(fd)}). Se usa la del nombre del archivo; revísala.`); info.iFecha=fd; }
  return {M:Mx,info,warn};
}
// JSON de la versión de escritorio (Python) → formato de esta página
function fromPython(o){ return {info:{iNombre:o.name||'',iSexo:o.sex||'',iNac:o.birth||'',iFecha:o.date||'',iEdad:o.age_cell!=null?String(o.age_cell):'',iAct:o.activity||'',iEval:o.evaluator||'',iNivel:o.isak_level||'',iEquipo:(o.equipment||[]).join(', '),iProt:o.protocol||'',iTMadre:o.talla_madre!=null?String(o.talla_madre):'',iTMadreO:o.origen_madre||'',iTPadre:o.talla_padre!=null?String(o.talla_padre):'',iTPadreO:o.origen_padre||'',clas:o.clasificacion||{}},M:o.M||{},COMPS:[],notes:o.notes||'',warn:o.warnings||[]}; }
const fdate=s=>s? s.split('-').reverse().join('-') : '—';
function stateJSON(){ return {app:'calculadora-cineantropometrica',version:1,info:getInfo(),M,COMPS,ETM,PREV,opts:{tol:$('tol').value,adj:$('oAdj').checked,conv:$('oConv').value,sup:$('oSup').value},notes:$('rNotes').value}; }
async function readAny(f){ const buf=await f.arrayBuffer();
  if(/\.json$/i.test(f.name)){ let o=JSON.parse(new TextDecoder().decode(buf));
    if(Array.isArray(o)) return {kind:'json',o:{kind:'base',records:o.map(x=>Object.assign({id:x.uid||uid(),savedAt:new Date().toISOString()},x.info?x:fromPython(x)))}};
    if(o.app==='pfk-python') o=fromPython(o);
    if(!o.M&&o.kind!=='base') throw new Error('el JSON no contiene medidas'); return {kind:'json',o}; }
  return {kind:'pfk',o:await parsePFK(buf,f.name)}; }
async function loadFile(f){
  try{ const {kind,o}=await readAny(f);
    CURID=null; if(typeof curTag==='function') setTimeout(curTag,0);
    PARSE_WARN=o.warn||[];
    if(kind==='json'&&o.kind==='base'){ throw new Error('es un respaldo de la base: impórtalo en el paso «Base de evaluaciones»'); }
    if(kind==='json'){ M=o.M||{}; COMPS=o.COMPS||[]; ETM=o.ETM||{}; PREV=o.PREV||null; setInfo(o.info||{}); if(o.opts){ $('tol').value=o.opts.tol||'n2'; $('oAdj').checked=!!o.opts.adj; $('oConv').value=o.opts.conv||'siri'; $('oSup').value=o.opts.sup||'cres'; } $('rNotes').value=o.notes||''; }
    else { M=o.M; INFO.forEach(id=>$(id).value= id==='iPop'? $(id).value : id==='iEtnia'? $(id).value : ''); setInfo(o.info); }
    if($('iNac').value&&$('iFecha').value) syncAge(); brandDefaults(); protFromEval();
    const n=ALLV.filter(k=>A.finalValue(M[k]||[])!=null).length;
    setMsg(`${kind==='pfk'?'PFK importada':'Evaluación cargada'}: ${f.name} · ${n} variables con valor.${!$('iSexo').value?' Falta el sexo.':''}`, !$('iSexo').value);
    fillMeasureInputs(); renderComps(); renderETM(); compute();
  }catch(e){ setMsg('No se pudo leer el archivo: '+(e&&e.message||e),true); }
}
$('file').addEventListener('change',e=>{ const f=e.target.files[0]; if(f) loadFile(f); e.target.value=''; });
$('fileBtn').addEventListener('keydown',e=>{ if(e.key==='Enter'||e.key===' '){ e.preventDefault(); $('file').click(); } });
const drop=$('drop');
['dragenter','dragover'].forEach(ev=>drop.addEventListener(ev,e=>{ e.preventDefault(); drop.classList.add('over'); }));
['dragleave','drop'].forEach(ev=>drop.addEventListener(ev,e=>{ e.preventDefault(); drop.classList.remove('over'); }));
drop.addEventListener('drop',e=>{ const f=e.dataTransfer.files[0]; if(f) loadFile(f); });
$('filePrev').addEventListener('change',async e=>{ const f=e.target.files[0]; e.target.value=''; if(!f) return;
  try{ const {kind,o}=await readAny(f); const Mp=o.M, inf=o.info||{}; const V={}; ALLV.forEach(k=>V[k]=A.finalValue(Mp[k]||[]));
    let edad=num(inf.iEdad); const a=A.ageOf(dateOf(inf.iNac),dateOf(inf.iFecha)); if(a!=null) edad=a;
    PREV={label:'Anterior'+(inf.iFecha?' · '+inf.iFecha.split('-').reverse().join('-'):''),V,sexo:inf.iSexo||$('iSexo').value,edad,file:f.name};
    $('prevMsg').textContent=`Comparando con ${f.name} (${PREV.label}).`; compute(); }
  catch(err){ $('prevMsg').textContent='No se pudo leer: '+(err&&err.message||err); } });
$('prevClear').addEventListener('click',()=>{ PREV=null; $('prevMsg').textContent='Sin evaluación anterior.'; compute(); });
$('clear').addEventListener('click',()=>{ CURID=null; curTag(); M={}; COMPS=[]; PREV=null; INFO.forEach(id=>{ if(id!=='iPop') $(id).value=''; }); $('rNotes').value=''; fillMeasureInputs(); renderComps(); setMsg('Datos borrados.'); compute(); });
$('demo').addEventListener('click',()=>{
  // deportista ficticio: no corresponde a ninguna persona
  const d={peso:[75.6],talla:[176.2],sentado:[91.5],env:[180.1],tri:[8.2,8.4,8.3],sub:[9.6,9.9,9.8],bic:[3.6,3.8,3.7],cres:[13.2,13.8,13.5],supra:[7.4,7.8,7.5],abd:[12.6,13.4,13.0],mus_p:[10.2,10.6,10.4],pan_p:[5.8,6.0,5.9],
    cab:[56.8],cue:[38.1],brel:[31.2,31.4],bflex:[33.9,34.1],ant:[27.6,27.8],mun:[16.9,17.0],tor:[98.4,98.8],cin:[78.6,78.9],cad:[95.2,95.6],mmax:[57.4,57.8],mmed:[53.2,53.4],pan:[37.1,37.3],tob:[22.3,22.4],
    biac:[40.2,40.4],tort:[29.4,29.6],torap:[19.6,19.8],biil:[28.4,28.6],hum:[7.0,7.0],fem:[9.7,9.8],bie:[5.6,5.6],bim:[7.2,7.3],acr:[33.6,33.8],rad:[25.9,26.1],dac:[19.4,19.5],ilio:[98.2,98.6],troc:[90.4,90.8],trtib:[44.1,44.3],tibl:[46.2,46.4],tibm:[38.0,38.2],pie:[26.4,26.6]};
  M={}; Object.entries(d).forEach(([k,a])=>M[k]=[a[0]??null,a[1]??null,a[2]??null]);
  setInfo({iNombre:'Deportista ficticio',iSexo:'M',iNac:'2001-03-15',iFecha:new Date().toISOString().slice(0,10),iAct:'Judo',iPop:'deportista',iEtnia:'',iEval:'',iNivel:'',iEquipo:''}); syncAge();
  COMPS=[{name:'Referencia de ejemplo',endo:2.0,meso:5.5,ecto:2.0}];
  brandDefaults(); setMsg('Ejemplo ficticio cargado (no corresponde a ninguna persona).'); fillMeasureInputs(); renderComps(); compute(); });
// ---------- descargas ----------
let DL=null; (async()=>{ try{ if(window.claude&&claude.use) DL=await claude.use('downloads'); }catch(e){ DL=null; } })();
const toast=m=>{ $('rMsg').textContent=m; clearTimeout(toast.h); toast.h=setTimeout(()=>$('rMsg').textContent='',7000); };
async function saveFile(name,data){
  if(DL){ try{ await DL.save({filename:name,data}); toast('Archivo guardado: '+name); return; } catch(e){ if(e&&e.code==='declined'){ toast('Descarga cancelada.'); return; } } }
  if(!window.__canDownload){ try{ const b=data instanceof Blob? data : new Blob([data],{type:'text/plain'});
      if(navigator.canShare&&window.File){ const fl=new File([b],name,{type:b.type}); if(navigator.canShare({files:[fl]})){ await navigator.share({files:[fl],title:name}); return; } }
      const u=URL.createObjectURL(b); window.open(u,'_blank'); toast('Se abrió en otra pestaña: usa «Compartir → Guardar en Archivos».'); return; }catch(e){ /* sigue con el método estándar */ } }
  try{ const b=data instanceof Blob? data : new Blob([data],{type:'text/plain'}); const u=URL.createObjectURL(b); const a=document.createElement('a'); a.href=u; a.download=name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(()=>URL.revokeObjectURL(u),4000); toast('Descarga iniciada: '+name); }
  catch(e){ toast('Este visor no permite descargas.'); }
}
const slug=s=>(s||'evaluado').normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/[^a-z0-9]+/gi,'-').replace(/^-|-$/g,'').toLowerCase()||'evaluado';
$('saveJson').addEventListener('click',()=>saveFile(`evaluacion_${slug($('iNombre').value)}_${$('iFecha').value||'sin-fecha'}.json`,new Blob([JSON.stringify(stateJSON(),null,1)],{type:'application/json'})));

// ---------- ETM por grupo de variables ----------
$('eGroup').innerHTML=A.GROUPS.map(g=>`<option value="${g.id}">${g.name}</option>`).join('');
const gOf=id=>A.GROUPS.find(g=>g.id===id);
function etmState(){ const g=$('eGroup').value; if(!ETM[g]) ETM[g]={n:+$('eN').value||5,k:+$('eK').value||2,data:[]}; return ETM[g]; }
function shapeETM(st,g){ const nv=gOf(g).vars.length; st.n=Math.round(+st.n); if(!(st.n>=1&&st.n<=60)) st.n=2; st.k=+st.k===3?3:2; if(!Array.isArray(st.data)) st.data=[]; while(st.data.length<st.n) st.data.push([]); st.data.length=st.n; st.data.forEach(s=>{ for(let v=0;v<nv;v++){ if(!s[v]) s[v]=[]; s[v].length=3; } }); }
function renderETM(){ if(typeof saveETM==='function') setTimeout(saveETM,0);
  const g=$('eGroup').value, G=gOf(g), st=etmState(); $('eN').value=st.n; $('eK').value=st.k; shapeETM(st,g);
  const k=st.k, tol=A.TOL[$('tol').value][G.tol];
  let h='<thead><tr><th rowspan="2">Sujeto</th>'+G.vars.map(v=>`<th colspan="${k}" style="text-align:center">${esc(v[1])}</th>`).join('')+'</tr><tr>'+G.vars.map(()=>[...Array(k)].map((_,j)=>`<th class="num">M${j+1}</th>`).join('')).join('')+'</tr></thead><tbody>';
  st.data.forEach((s,i)=>{ h+=`<tr><td class="num">${i+1}</td>`+G.vars.map((v,vi)=>[...Array(k)].map((_,j)=>{ const x=s[vi][j]; return `<td><input type="number" step="0.1" data-s="${i}" data-v="${vi}" data-m="${j}" value="${isF(x)?x:''}" aria-label="${esc(v[1])} sujeto ${i+1} medida ${j+1}"></td>`; }).join('')).join('')+'</tr>'; });
  $('eTable').innerHTML=h+'</tbody>';
  renderETMRes();
}
function etmResults(g){ const st=ETM[g]; if(!st) return []; const G=gOf(g), tol=A.TOL[$('tol').value][G.tol];
  return G.vars.map((v,vi)=>{ const rows=st.data.map(s=>(s[vi]||[]).slice(0,st.k)); const r=A.temGroup(rows); return r? Object.assign({name:v[1],unit:v[2],tol},r) : null; }).filter(Boolean); }
function renderETMRes(){
  const g=$('eGroup').value, res=etmResults(g);
  $('eRes').tBodies[0].innerHTML= res.length? res.map(r=>`<tr><td>${esc(r.name)}</td><td class="num">${r.n}</td><td class="num">${fmt(r.mean,2)} ${r.unit}</td><td class="num">${fmt(r.tem,3)} ${r.unit}</td><td class="num${r.temPct>r.tol?' bad':''}">${fmt(r.temPct,2)} %</td><td class="num">${r.R!=null?fmt(r.R,3):'–'}</td><td class="num">≤ ${fmt(r.tol,1)} %</td><td>${r.temPct>r.tol?'<span class="chip warn">fuera de tolerancia</span>':'<span class="chip ok">dentro</span>'}</td></tr>`).join('')
    : '<tr><td colspan="8" class="note">Ingresa al menos dos medidas en al menos un sujeto.</td></tr>';
  $('eAll').tBodies[0].innerHTML=etmSummary().map(s=>`<tr><td>${s.name}</td><td class="num">${s.nv}</td><td class="num">${s.n}</td><td class="num">${fmt(s.mu,2)} %</td><td class="num">${fmt(s.mx,2)} %</td><td class="num${s.out?' bad':''}">${s.out}</td></tr>`).join('')||'<tr><td colspan="6" class="note">Sin datos todavía.</td></tr>';
}
function etmSummary(){ return A.GROUPS.map(G=>{ const r=etmResults(G.id); if(!r.length) return null; return {name:G.name,nv:r.length,n:Math.max(...r.map(x=>x.n)),mu:r.reduce((s,x)=>s+x.temPct,0)/r.length,mx:Math.max(...r.map(x=>x.temPct)),out:r.filter(x=>x.temPct>x.tol).length,rows:r}; }).filter(Boolean); }
$('eTable').addEventListener('input',e=>{ const t=e.target; if(t.dataset.s==null) return; const st=etmState(); st.data[+t.dataset.s][+t.dataset.v][+t.dataset.m]=num(t.value); renderETMRes(); saveETM(); });
$('eGroup').addEventListener('change',renderETM);
$('eN').addEventListener('change',()=>{ const v=Math.min(60,Math.round(num($('eN').value))); if(!(v>=2)||v===etmState().n) return; etmState().n=v; renderETM(); });
$('eK').addEventListener('change',()=>{ const k=+$('eK').value; if(k===etmState().k) return; etmState().k=k; renderETM(); });
$('eClear').addEventListener('click',()=>{ delete ETM[$('eGroup').value]; renderETM(); });
$('eFromEval').addEventListener('click',()=>{ const g=$('eGroup').value, G=gOf(g), st=etmState(); shapeETM(st,g);
  let i=st.data.findIndex(s=>s.every(v=>v.every(x=>!isF(x)))); if(i<0){ st.n++; shapeETM(st,g); i=st.n-1; }
  G.vars.forEach((v,vi)=>{ const m=M[v[0]]||[]; st.data[i][vi]=[m[0]??null,m[1]??null,m[2]??null]; }); if(G.vars.some(v=>isF((M[v[0]]||[])[2]))) st.k=3; renderETM(); });
$('eUsePaste').addEventListener('click',()=>{ const g=$('eGroup').value, G=gOf(g), st=etmState(), k=st.k;
  const lines=$('ePaste').value.split(/\r?\n/).filter(l=>l.trim()); if(!lines.length) return;
  st.n=Math.max(2,lines.length); st.data=[]; shapeETM(st,g);
  lines.forEach((l,i)=>{ const c=l.split(/\t|;/).map(num); G.vars.forEach((v,vi)=>{ for(let j=0;j<k;j++) st.data[i][vi][j]=c[vi*k+j]??null; }); }); renderETM(); });

// ---------- comparaciones de somatotipo ----------
function renderComps(){
  $('cTable').tBodies[0].innerHTML=COMPS.map((c,i)=>`<tr><td><input class="nm" data-c="${i}" data-f="name" value="${esc(c.name)}"></td>${['endo','meso','ecto'].map(f=>`<td><input type="number" step="0.1" data-c="${i}" data-f="${f}" value="${isF(c[f])?c[f]:''}"></td>`).join('')}<td class="num" data-x="${i}"></td><td class="num" data-y="${i}"></td><td class="num" data-sdd="${i}"></td><td class="num" data-sad="${i}"></td><td><button class="btn sm" data-del="${i}" aria-label="Quitar">×</button></td></tr>`).join('')||'<tr><td colspan="9" class="note">Sin comparaciones.</td></tr>';
  updateComps();
}
function compList(){ return COMPS.map(c=>isF(c.endo)&&isF(c.meso)&&isF(c.ecto)? Object.assign({name:c.name||'Comparación'},A.somaFrom(c.endo,c.meso,c.ecto)) : null); }
function updateComps(){ const S=R&&R.S&&R.S.ok? R.S : null; compList().forEach((c,i)=>{ const q=s=>$('cTable').querySelector(s); if(!q(`[data-x="${i}"]`)) return;
  q(`[data-x="${i}"]`).textContent=c?fmt(c.X,2):''; q(`[data-y="${i}"]`).textContent=c?fmt(c.Y,2):''; q(`[data-sdd="${i}"]`).textContent=c&&S?fmt(A.sdd(S,c),2):''; q(`[data-sad="${i}"]`).textContent=c&&S?fmt(A.sad(S,c),2):''; }); }
$('cTable').addEventListener('input',e=>{ const t=e.target; if(t.dataset.c==null) return; COMPS[+t.dataset.c][t.dataset.f]= t.dataset.f==='name'? t.value : num(t.value); updateComps(); drawSoma($('cSoma')); });
$('cTable').addEventListener('click',e=>{ const b=e.target.closest('[data-del]'); if(!b) return; COMPS.splice(+b.dataset.del,1); renderComps(); drawSoma($('cSoma')); });
$('cAdd').addEventListener('click',()=>{ COMPS.push({name:'Comparación '+(COMPS.length+1),endo:null,meso:null,ecto:null}); renderComps(); });
$('cSelf').addEventListener('click',()=>{ if(!R||!R.S.ok) return; COMPS.push({name:($('iNombre').value||'Evaluado')+($('iFecha').value?' · '+$('iFecha').value.split('-').reverse().join('-'):''),endo:+R.S.endo.toFixed(1),meso:+R.S.meso.toFixed(1),ecto:+R.S.ecto.toFixed(1)}); renderComps(); drawSoma($('cSoma')); });
$('cLines').addEventListener('change',()=>drawSoma($('cSoma')));

// ---------- cálculo ----------
let tmr=null; function schedule(){ clearTimeout(tmr); tmr=setTimeout(compute,120); }
function valuesOf(){ const V={}; ALLV.forEach(k=>V[k]=A.finalValue(M[k]||[])); return V; }
function compute(){
  const V=valuesOf(), sexo=$('iSexo').value||null, edad=num($('iEdad').value), pop=$('iPop').value, sup=$('oSup').value;
  const K=A.kerr(V,sexo,edad,{ajustar:$('oAdj').checked}), S=A.somatotype(V), P=A.phantom(V);
  const T=A.twoComp(V,{sexo,edad,pop,sup,conv:$('oConv').value}), L=A.leeSMM(V,sexo,edad,$('iEtnia').value), F=A.fourComp(V,sexo,sup), I=A.indices(V,K,S);
  let PV=null; if(PREV&&PREV.V){ PV={label:PREV.label,K:A.kerr(PREV.V,PREV.sexo||sexo,PREV.edad,{ajustar:$('oAdj').checked}),S:A.somatotype(PREV.V),P:A.phantom(PREV.V)}; }
  R={V,sexo,edad,pop,K,S,P,T,L,F,I,PV}; R.PF=perfilDe(V,sexo,edad); renderQC(); render(); renderPerfil(); renderNgCmp();
}
// ---------- perfil por edad (niños y jóvenes / adulto mayor) ----------
// el del protocolo elegido o, si el protocolo no lo fija, el que corresponde a la edad
function perfilDe(V,sexo,edad){
  const ex=A.ageOf(dateOf($('iNac').value),dateOf($('iFecha').value)); if(ex!=null) edad=ex;     // edad exacta (meses OMS)
  const p=(PROT&&PROT.perfil&&A.PERFILES[PROT.perfil])||A.perfilPorEdad(edad); if(!p) return null;
  const VV=Object.assign({},V,{talla_madre:num($('iTMadre').value),talla_padre:num($('iTPadre').value),origen_madre:$('iTMadreO').value,origen_padre:$('iTPadreO').value});
  const rows=A.evaluarPerfil(p,VV,sexo,edad); return rows.some(r=>r.valor!=null)? {p,rows,edad,sexo,bmi:isF(V.peso)&&isF(V.talla)?V.peso/Math.pow(V.talla/100,2):null} : null; }
// IMC para la edad (OMS 2007): líneas oficiales −3…+3 DE y las visitas [{edad, imc, label, col}]
function growthE(el,pts,sex){
  const t=A.REF.oms&&A.REF.oms.sexo[sex]; if(!t) return echEmpty(el,'Sin tablas OMS');
  const ch=ech(el,()=>growthE(el,pts,sex)); el.__draw=d=>growthE(d,pts,sex);
  const ST={0:[C.ink,2.2,'solid'],1:[C.muted,1.3,'dashed'],'-1':[C.muted,1.3,'dashed'],2:['#ec835a',1.5,'solid'],'-2':['#ec835a',1.5,'solid'],3:['#d03b3b',1.5,'solid'],'-3':['#d03b3b',1.5,'solid']};
  const lines=[-3,-2,-1,0,1,2,3].map(k=>{ const [c,w,ty]=ST[k], lab=k===0?'mediana':(k>0?'+':'−')+Math.abs(k)+' DE';
    return {type:'line',name:lab,data:t.mes.map((m,i)=>[m/12,t.sd[String(k)][i]]),showSymbol:false,silent:true,lineStyle:{color:c,width:w,type:ty},z:1,
      endLabel:{show:true,formatter:lab,color:c,fontFamily:EF.sans,fontSize:10.5}}; });
  const vis=pts.filter(p=>isF(p.imc)&&isF(p.edad));
  ch.setOption({animation:!SNAP,grid:{left:8,right:70,top:36,bottom:30,containLabel:true},
    tooltip:echTip({trigger:'item',formatter:q=>{ const p=vis[q.dataIndex]; return p? tBox(esc(p.label),C.ink,[tRow('Edad',fmt(p.edad,1)+' años'),tRow('IMC',fmt(p.imc,1)+' kg·m⁻²')]):''; }}),
    xAxis:Object.assign(echAxis(),{type:'value',min:5,max:19,interval:1,name:'edad (años)',nameLocation:'middle',nameGap:24,nameTextStyle:{color:C.muted,fontFamily:EF.sans}}),
    yAxis:Object.assign(echAxis(),{type:'value',scale:true,name:'IMC (kg·m⁻²)',nameTextStyle:{color:C.muted,fontFamily:EF.sans,align:'left'}}),
    series:lines.concat([{type:'line',name:'visitas',data:vis.map(p=>[p.edad,p.imc]),symbolSize:10,lineStyle:{color:C.c1,width:1.5},z:3,
      itemStyle:{color:C.c1,borderColor:C.surface,borderWidth:2},label:{show:true,position:'top',fontFamily:EF.mono,fontSize:10.5,color:C.ink,formatter:q=>q.dataIndex===0||q.dataIndex===vis.length-1?vis[q.dataIndex].label:''}}])},{notMerge:true});
}
const PF_STYLE={ok:['#0a7f0a','✓'],alerta:['#b4541f','!'],riesgo:['#c2410c','▲'],info:['#1c5cab','•'],'':['#52514e','']};
function matBar(mo){ const lo=-4, hi=4, w=640, x=v=>20+(Math.min(Math.max(v,lo),hi)-lo)/(hi-lo)*(w-40);
  const z=[[-4,-1,'#e8eef7','pre-PHV'],[-1,1,'#fbeadf','circa-PHV'],[1,4,'#e3f1e3','post-PHV']].map(([a,b,c,t])=>`<rect x="${x(a).toFixed(1)}" y="18" width="${(x(b)-x(a)).toFixed(1)}" height="18" fill="${c}"/><text x="${((x(a)+x(b))/2).toFixed(1)}" y="31" text-anchor="middle" font-size="11" fill="#3d4a5a">${t}</text>`).join('');
  let tk=''; for(let v=-4;v<=4;v++) tk+=`<text x="${x(v).toFixed(1)}" y="52" text-anchor="middle" font-size="10" fill="#52514e">${v===0?'0':(v>0?'+':'−')+Math.abs(v)}</text>`;
  return `<svg viewBox="0 0 ${w} 58" style="width:100%;max-width:${w}px;overflow:visible;background:#fff;border-radius:8px" role="img" aria-label="Offset de madurez" font-family="IBM Plex Sans, Arial, sans-serif">${z}${tk}<path d="M${x(mo).toFixed(1)},16 l-6,-9 h12 z" fill="#15202e"/><text x="${x(mo).toFixed(1)}" y="6" text-anchor="middle" font-size="11" font-weight="700" fill="#15202e">${sg(mo,2)} años</text></svg><p class="note">Años respecto del pico de velocidad de crecimiento en estatura (PHV): negativo = antes, positivo = después.</p>`; }
function pfTableHTML(rows,cls){ const n=cls==='n'?'n':'num'; let g=null, h=`<thead><tr><th>Indicador</th><th class="${n}">Valor</th><th>Interpretación</th><th>Referencia</th></tr></thead><tbody>`;
  rows.forEach(r=>{ if(r.grupo!==g){ g=r.grupo; h+=`<tr class="grp"><td colspan="4">${esc(g)}</td></tr>`; }
    if(r.valor==null){ const miss=r.faltan.map(k=>k==='edad'||k==='sexo'?k:kname(k)).join(', ');
      h+=`<tr><td>${esc(r.nombre)}</td><td class="${n}">–</td><td colspan="2" class="note">No calculado: ${esc(r.motivo||(miss?'falta '+miss:'no se pudo calcular'))}.</td></tr>`; return; }
    const [c,sy]=PF_STYLE[r.nivel]||PF_STYLE[''];
    h+=`<tr><td>${esc(r.nombre)}${r.nota?`<br><span class="note" style="font-size:11.5px">${esc(r.nota)}</span>`:''}</td><td class="${n}"><b>${fmt(r.valor,r.dec)}</b> ${esc(r.unidad)}</td><td>${r.categoria?`<b style="color:${c}">${sy}</b> ${esc(r.categoria)}`:''}${r.alertas.map(a=>`<br><span class="chip warn">${esc(a)}</span>`).join('')}</td><td style="font-size:11.5px">${esc(r.cita)}</td></tr>`; });
  return h+'</tbody>'; }
function renderPerfil(){ const box=$('secPerfil'), F=R&&R.PF, on=F&&secInd().indexOf('perfil')>=0; box.hidden=!on; if(!on) return;
  $('pfTitle').textContent='Perfil por edad: '+F.p.nombre; $('pfDesc').textContent=F.p.descripcion;
  const mo=F.rows.find(r=>(r.id==='mo_moore'||r.id==='mo_mirwald')&&r.valor!=null);
  $('pfMat').innerHTML=mo? `<h3>Maduración somática · ${esc(mo.nombre)}</h3>`+matBar(mo.valor) : '';
  $('pfTable').innerHTML=pfTableHTML(F.rows);
  const g=F.rows.find(r=>r.id==='imc_oms'&&r.valor!=null); $('pfGrowth').hidden=!g;
  if(g) growthE($('pfGrowthE'),[{edad:F.edad,imc:F.bmi,label:fdate($('iFecha').value)}],F.sexo); }
['oAdj','oConv','oSup','oShowNa','rEq'].forEach(id=>$(id).addEventListener('change',compute));
const kname=k=>A.VAR[k]? A.VAR[k].name.toLowerCase() : k;
const missTxt=m=>'Faltan: '+m.map(kname).join(', ')+'.';

// ---------- colores y gráficos ----------
let C={}, EXPORT_SCALE=0;
function readColors(){ const cs=getComputedStyle(document.documentElement); ['bg','surface','sunk','ink','muted','line','accent','warn','ok','bad','adip','musc','osea','resid','piel','prev','c1','c2','c3','c4','c5'].forEach(k=>C[k]=cs.getPropertyValue('--'+k).trim()); }
function sizeCanvas(c){ const r=c.getBoundingClientRect(), d=EXPORT_SCALE||window.devicePixelRatio||1; const w=Math.max(10,Math.round(r.width*d)), h=Math.max(10,Math.round(r.height*d)); if(c.width!==w||c.height!==h){c.width=w;c.height=h;} return {w,h,d}; }
const FONT=(px,d,w,fam)=>`${w?w+' ':''}${px*d}px ${fam==='m'?'"IBM Plex Mono", monospace':'"IBM Plex Sans", sans-serif'}`;
function emptyMsg(c,t){ if(isEch(c)) return echEmpty(c,t); const {w,h,d}=sizeCanvas(c), ctx=c.getContext('2d'); ctx.clearRect(0,0,w,h); ctx.fillStyle=C.muted; ctx.font=FONT(12.5,d); ctx.textAlign='center'; ctx.textBaseline='middle'; ctx.fillText(t,w/2,h/2); }
const KC=['adip','musc','osea','resid','piel'];
function drawKerr(c){
  if(isEch(c)) return kerrE(c);
  const K=R&&R.K; if(!K||!K.ok) return emptyMsg(c, K&&K.missing? 'Faltan medidas para el fraccionamiento' : 'Sin datos');
  const {w,h,d}=sizeCanvas(c), ctx=c.getContext('2d'); ctx.clearRect(0,0,w,h);
  const cx=Math.min(w*0.32,h*0.52), cy=h/2, ro=Math.min(cx-10*d,h/2-12*d), ri=ro*0.58; let a0=-Math.PI/2;
  const tot=K.comp.reduce((s,x)=>s+x.kg,0);
  K.comp.forEach((x,i)=>{ const a1=a0+2*Math.PI*x.kg/tot; ctx.beginPath(); ctx.arc(cx,cy,ro,a0,a1); ctx.arc(cx,cy,ri,a1,a0,true); ctx.closePath(); ctx.fillStyle=C[KC[i]]; ctx.fill(); ctx.strokeStyle=C.surface; ctx.lineWidth=2*d; ctx.stroke();
    const am=(a0+a1)/2, p=x.kg/tot*100; if(p>4){ ctx.fillStyle='#FFFFFF'; ctx.font=FONT(11.5,d,600); ctx.textAlign='center'; ctx.textBaseline='middle'; ctx.fillText(fmt(p,1)+'%',cx+Math.cos(am)*(ri+ro)/2,cy+Math.sin(am)*(ri+ro)/2); } a0=a1; });
  ctx.fillStyle=C.ink; ctx.textAlign='center'; ctx.textBaseline='middle'; ctx.font=FONT(19,d,700,'m'); ctx.fillText(fmt(K.est,1)+' kg',cx,cy-9*d); ctx.fillStyle=C.muted; ctx.font=FONT(10.5,d); ctx.fillText('peso estructurado',cx,cy+10*d);
  // barras: kg por componente y Δ con la evaluación anterior
  const X0=cx+ro+28*d, X1=w-10*d, rowH=Math.min(46*d,(h-30*d)/5), Y0=(h-rowH*5)/2, mx=Math.max(...K.comp.map(x=>x.kg))*1.12, PK=R.PV&&R.PV.K&&R.PV.K.ok? R.PV.K : null;
  K.comp.forEach((x,i)=>{ const y=Y0+i*rowH; ctx.fillStyle=C.muted; ctx.font=FONT(11,d); ctx.textAlign='left'; ctx.textBaseline='top'; ctx.fillText(x.name.replace('Masa ','').replace('de ',''),X0,y);
    const bw=(X1-X0-70*d)*x.kg/mx; ctx.fillStyle=C[KC[i]]; ctx.fillRect(X0,y+15*d,bw,14*d);
    if(PK){ const pw=(X1-X0-70*d)*PK.comp[i].kg/mx; ctx.strokeStyle=C.ink; ctx.lineWidth=1.5*d; ctx.setLineDash([3*d,2*d]); ctx.beginPath(); ctx.moveTo(X0+pw,y+12*d); ctx.lineTo(X0+pw,y+32*d); ctx.stroke(); ctx.setLineDash([]); }
    ctx.fillStyle=C.ink; ctx.font=FONT(12,d,600,'m'); ctx.textBaseline='middle'; ctx.fillText(fmt(x.kg,1)+' kg',X0+bw+6*d,y+22*d);
    if(PK){ const dv=x.kg-PK.comp[i].kg; ctx.fillStyle=C.muted; ctx.font=FONT(10,d,0,'m'); ctx.fillText(sg(dv,1),X0+bw+6*d,y+36*d); } });
}
// gráfico de ecuaciones: % grasa por ecuación con la masa adiposa de Kerr como referencia
function eqRows(forReport){ const T=R? R.T : []; return T.filter(t=>t.pct!=null&&(forReport? true : true)); }
function drawEq(c,list){
  if(isEch(c)) return eqE(c,list);
  const rows=(list||eqRows()).filter(t=>t.pct!=null); if(!rows.length) return emptyMsg(c,'Sin ecuaciones aplicables');
  const fixed=!!list; if(!fixed){ const hh=Math.max(160,46+rows.length*24)+'px'; if(c.style.height!==hh) c.style.height=hh; }
  const {w,h,d}=sizeCanvas(c), ctx=c.getContext('2d'); ctx.clearRect(0,0,w,h);
  ctx.font=FONT(11,d); const lw=Math.min(Math.max(...rows.map(t=>ctx.measureText(t.name).width))+12*d,w*0.5);
  const kp=R.K&&R.K.ok? R.K.by.adip.pctPeso : null, vals=rows.map(t=>t.pct).concat(kp!=null?[kp]:[]);
  let lo=Math.floor(Math.min(...vals)/5)*5-2, hi=Math.ceil(Math.max(...vals)/5)*5+2; lo=Math.max(0,lo);
  const X0=lw+8*d, X1=w-14*d, Y0=8*d, Y1=h-30*d, rh=(Y1-Y0)/rows.length, sx=v=>X0+(v-lo)/(hi-lo)*(X1-X0);
  ctx.strokeStyle=C.line; ctx.lineWidth=1*d; ctx.fillStyle=C.muted; ctx.font=FONT(10.5,d,0,'m'); ctx.textAlign='center'; ctx.textBaseline='top';
  const st=(hi-lo)>30?10:5; for(let v=Math.ceil(lo/st)*st; v<=hi; v+=st){ const X=sx(v); ctx.beginPath(); ctx.moveTo(X,Y0); ctx.lineTo(X,Y1); ctx.stroke(); ctx.fillText(v+'',X,Y1+5*d); }
  ctx.textAlign='right'; ctx.fillText('% grasa',X1,Y1+17*d);
  if(kp!=null){ const X=sx(kp); ctx.strokeStyle=C.adip; ctx.lineWidth=2*d; ctx.setLineDash([6*d,4*d]); ctx.beginPath(); ctx.moveTo(X,Y0); ctx.lineTo(X,Y1); ctx.stroke(); ctx.setLineDash([]); }
  rows.forEach((t,i)=>{ const y=Y0+(i+0.5)*rh, X=sx(t.pct), col=t.status==='ok'? C.accent : C.warn;
    ctx.fillStyle=C.ink; ctx.font=FONT(11,d); ctx.textAlign='right'; ctx.textBaseline='middle'; let lab=t.name; while(ctx.measureText(lab).width>lw-8*d&&lab.length>6) lab=lab.slice(0,-2)+'…'; ctx.fillText(lab,X0-8*d,y);
    ctx.strokeStyle=col; ctx.globalAlpha=.35; ctx.beginPath(); ctx.moveTo(X0,y); ctx.lineTo(X,y); ctx.stroke(); ctx.globalAlpha=1;
    ctx.fillStyle=col; ctx.beginPath(); ctx.arc(X,y,5*d,0,7); ctx.fill(); ctx.fillStyle=C.muted; ctx.font=FONT(10.5,d,0,'m'); ctx.textAlign='left'; ctx.fillText(fmt(t.pct,1),X+8*d,y); });
}
// somatocarta: triángulo de Reuleaux (Carter y Heath, 1990; construcción de Siders y Rue, 1992)
const COMPCOL=['c1','c2','c3','c4','c5'];
// pts: [{X,Y,name,col,r,fill}]; o.mode: 'star' (une cada punto con o.center) o 'path' (une en orden con flechas)
function drawSomaCore(c,pts,o){
  if(isEch(c)) return somaE(c,pts,o);
  o=o||{}; const {w,h,d}=sizeCanvas(c), ctx=c.getContext('2d'); ctx.clearRect(0,0,w,h);
  let xmn=-10,xmx=10,ymn=-11,ymx=16; pts.forEach(p=>{ xmn=Math.min(xmn,Math.floor(p.X)-1); xmx=Math.max(xmx,Math.ceil(p.X)+1); ymn=Math.min(ymn,Math.floor(p.Y)-1); ymx=Math.max(ymx,Math.ceil(p.Y)+1); });
  const R3=Math.sqrt(3), m={l:36*d,r:14*d,t:22*d,b:30*d};
  const s=Math.min((w-m.l-m.r)/(xmx-xmn),(h-m.t-m.b)/((ymx-ymn)/R3));
  const ox=m.l+((w-m.l-m.r)-s*(xmx-xmn))/2, oy=m.t+((h-m.t-m.b)-s*(ymx-ymn)/R3)/2;
  const px=X=>ox+(X-xmn)*s, py=Y=>oy+(ymx-Y)*s/R3;
  ctx.strokeStyle=C.line; ctx.lineWidth=1*d; ctx.fillStyle=C.muted; ctx.font=FONT(10,d,0,'m');
  for(let X=Math.ceil(xmn);X<=xmx;X++){ ctx.globalAlpha=X%2?0.35:0.8; ctx.beginPath(); ctx.moveTo(px(X),py(ymx)); ctx.lineTo(px(X),py(ymn)); ctx.stroke(); ctx.globalAlpha=1; if(X%2===0){ ctx.textAlign='center'; ctx.textBaseline='top'; ctx.fillText(X,px(X),py(ymn)+4*d); } }
  for(let Y=Math.ceil(ymn/2)*2;Y<=ymx;Y+=2){ ctx.globalAlpha=Y%4?0.35:0.8; ctx.beginPath(); ctx.moveTo(px(xmn),py(Y)); ctx.lineTo(px(xmx),py(Y)); ctx.stroke(); ctx.globalAlpha=1; if(Y%4===0){ ctx.textAlign='right'; ctx.textBaseline='middle'; ctx.fillText(Y,px(xmn)-5*d,py(Y)); } }
  ctx.textAlign='right'; ctx.textBaseline='bottom'; ctx.fillText('X',px(xmx)-2*d,py(ymn)-3*d); ctx.textAlign='left'; ctx.textBaseline='top'; ctx.fillText('Y',px(xmn)+4*d,py(ymx)+2*d);
  const VE=[[-6,-6],[0,12],[6,-6]].map(([X,Y])=>[px(X),py(Y)]), rad=Math.hypot(VE[0][0]-VE[2][0],VE[0][1]-VE[2][1]);
  ctx.strokeStyle=C.ink; ctx.lineWidth=1.8*d; ctx.beginPath();
  [[1,0,2],[0,2,1],[2,1,0]].forEach(([cI,aI,bI])=>{ const [cx,cy]=VE[cI]; const a=Math.atan2(VE[aI][1]-cy,VE[aI][0]-cx), b=Math.atan2(VE[bI][1]-cy,VE[bI][0]-cx); let dl=b-a; while(dl>Math.PI) dl-=2*Math.PI; while(dl<=-Math.PI) dl+=2*Math.PI; ctx.moveTo(VE[aI][0],VE[aI][1]); ctx.arc(cx,cy,rad,a,b,dl<0); });
  ctx.stroke();
  const O=[px(0),py(0)]; ctx.lineWidth=1*d; ctx.strokeStyle=C.muted; ctx.setLineDash([4*d,4*d]);
  VE.forEach(([x,y])=>{ const dx=O[0]-x, dy=O[1]-y, L=Math.hypot(dx,dy); ctx.beginPath(); ctx.moveTo(x,y); ctx.lineTo(x+dx/L*rad,y+dy/L*rad); ctx.stroke(); });
  ctx.setLineDash([]);
  ctx.fillStyle=C.ink; ctx.font=FONT(11.5,d,600); ctx.textBaseline='middle';
  ctx.textAlign='center'; ctx.fillText('MESOMORFIA',VE[1][0],VE[1][1]-12*d);
  ctx.textAlign='right'; ctx.fillText('ENDOMORFIA',VE[0][0]-8*d,VE[0][1]); ctx.textAlign='left'; ctx.fillText('ECTOMORFIA',VE[2][0]+8*d,VE[2][1]);
  // uniones
  const arrow=(x0,y0,x1,y1,col)=>{ const L=Math.hypot(x1-x0,y1-y0); if(L<14*d) return; const ux=(x1-x0)/L, uy=(y1-y0)/L, sx0=x0+ux*8*d, sy0=y0+uy*8*d, ex=x1-ux*9*d, ey=y1-uy*9*d; ctx.strokeStyle=col; ctx.fillStyle=col; ctx.lineWidth=1.8*d; ctx.beginPath(); ctx.moveTo(sx0,sy0); ctx.lineTo(ex,ey); ctx.stroke(); const a=Math.atan2(ey-sy0,ex-sx0), Lh=7*d; ctx.beginPath(); ctx.moveTo(ex,ey); ctx.lineTo(ex-Lh*Math.cos(a-0.45),ey-Lh*Math.sin(a-0.45)); ctx.lineTo(ex-Lh*Math.cos(a+0.45),ey-Lh*Math.sin(a+0.45)); ctx.closePath(); ctx.fill(); };
  if(o.mode==='path') for(let i=1;i<pts.length;i++) arrow(px(pts[i-1].X),py(pts[i-1].Y),px(pts[i].X),py(pts[i].Y),pts[i].col);
  if(o.mode==='star'&&o.center&&o.lines) pts.forEach(p=>{ if(p===o.center) return; ctx.strokeStyle=p.col; ctx.globalAlpha=.6; ctx.lineWidth=1.3*d; ctx.setLineDash(p.fill===false?[4*d,3*d]:[2*d,3*d]); ctx.beginPath(); ctx.moveTo(px(o.center.X),py(o.center.Y)); ctx.lineTo(px(p.X),py(p.Y)); ctx.stroke(); ctx.setLineDash([]); ctx.globalAlpha=1; });
  // puntos (etiquetas que no se pisan: se desplazan hacia abajo si chocan)
  const placed=[];
  pts.forEach(p=>{ const x=px(p.X), y=py(p.Y), r=(p.r||5.5)*d; ctx.beginPath(); ctx.arc(x,y,r,0,7); if(p.fill!==false){ ctx.fillStyle=p.col; ctx.fill(); ctx.strokeStyle=C.surface; ctx.lineWidth=2*d; ctx.stroke(); } else { ctx.strokeStyle=p.col; ctx.lineWidth=2.4*d; ctx.stroke(); }
    if(p.num){ ctx.fillStyle='#fff'; ctx.font=FONT(11,d,700); ctx.textAlign='center'; ctx.textBaseline='middle'; ctx.fillText(String(p.num),x,y+0.5*d); } });
  pts.forEach(p=>{ if(!p.name) return; const x=px(p.X), y=py(p.Y); ctx.font=FONT(10.5,d,600); const tw=ctx.measureText(p.name).width; let tx=x+9*d, ty=y-17*d; if(tx+tw>w-4*d) tx=x-9*d-tw;
    for(let k=0;k<8&&placed.some(q=>tx<q[0]+q[2]&&tx+tw>q[0]&&ty<q[1]+14*d&&ty+14*d>q[1]);k++) ty+=15*d; placed.push([tx,ty,tw]);
    ctx.fillStyle=C.surface; ctx.globalAlpha=.85; ctx.fillRect(tx-2*d,ty,tw+4*d,13*d); ctx.globalAlpha=1; ctx.fillStyle=p.col; ctx.textAlign='left'; ctx.textBaseline='top'; ctx.fillText(p.name,tx,ty+1*d); });
  if(!pts.length&&o.empty){ ctx.fillStyle=C.muted; ctx.font=FONT(12,d); ctx.textAlign='center'; ctx.textBaseline='middle'; ctx.fillText(o.empty,w/2,py(-2)); }
}
function drawSoma(c){
  const S=R&&R.S&&R.S.ok? R.S : null, comps=compList().map((x,i)=>x&&Object.assign(x,{col:C[COMPCOL[i%5]]})).filter(Boolean);
  const pv=R&&R.PV&&R.PV.S&&R.PV.S.ok? Object.assign({name:R.PV.label,col:C.prev,fill:false},R.PV.S) : null; if(pv) comps.unshift(pv);
  const me=S? Object.assign({name:$('iNombre').value||'Evaluado',col:C.accent,r:7.5},S) : null;
  const pts=comps.concat(me?[me]:[]);
  drawSomaCore(c,pts,{mode:'star',center:me,lines:$('cLines').checked,empty:R&&R.S&&R.S.missing? 'Faltan medidas para el somatotipo' : 'Sin somatotipo todavía'});
  const lg=[S?`<span style="color:var(--accent)">${esc(me.name)} ${fmt(S.endo,1)}–${fmt(S.meso,1)}–${fmt(S.ecto,1)}</span>`:''].concat(comps.map(p=>`<span style="color:${p.col}">${esc(p.name)} ${fmt(p.endo,1)}–${fmt(p.meso,1)}–${fmt(p.ecto,1)}</span>`));
  if(c.id==='cSoma') $('sLeg').innerHTML=lg.join('');
}
// perfil de proporcionalidad Phantom (perfil clásico de Ross)
const PH_GROUPS=[['gen','Masas y dimensiones generales'],['pl','Pliegues cutáneos'],['pe','Perímetros'],['di','Diámetros'],['lo','Longitudes']];
function phRows(P,K,g){
  if(!P||!P.ok) return [];
  if(g==='gen'){ const r=P.rows.filter(x=>['peso','sentado','env'].includes(x.key)).map(x=>({name:x.name,z:x.z,key:x.key}));
    if(K&&K.ok){ [['adip','Masa adiposa (Kerr)'],['musc','Masa muscular (Kerr)'],['osea','Masa ósea del cuerpo (Kerr)'],['resid','Masa residual (Kerr)']].forEach(([k,n])=>r.push({name:n,z:k==='osea'? K.by.osea.sub[1][2] : K.by[k].z,key:'k_'+k})); }
    return r; }
  return P.rows.filter(x=>x.group===g).map(x=>({name:x.name,z:x.z,key:x.key}));
}
// series: [{rows:[{key,name,z}], col, open}] — la última es la principal y fija el orden de las variables
function drawProfileMulti(c,series,fixed){
  if(isEch(c)) return profileE(c,series,fixed);
  const keys=[], names={}; series.slice().reverse().forEach(sr=>sr.rows.forEach(r=>{ if(!names[r.key]){ names[r.key]=r.name; keys.push(r.key); } }));
  if(!keys.length) return emptyMsg(c,'Sin datos');
  if(!fixed){ const hh=(44+keys.length*22)+'px'; if(c.style.height!==hh) c.style.height=hh; }
  const {w,h,d}=sizeCanvas(c), ctx=c.getContext('2d'); ctx.clearRect(0,0,w,h);
  ctx.font=FONT(11,d); const lw=Math.min(Math.max(...keys.map(k=>ctx.measureText(names[k]).width))+12*d,w*0.48);
  const zs=[].concat(...series.map(sr=>sr.rows.map(r=>r.z))).filter(isFinite), zm=Math.max(3,Math.ceil(Math.max(...zs.map(Math.abs))));
  const X0=lw+6*d, X1=w-12*d, Y0=8*d, Y1=h-28*d, rh=(Y1-Y0)/keys.length, sx=z=>X0+(z+zm)/(2*zm)*(X1-X0), yy=i=>Y0+(i+0.5)*rh;
  ctx.fillStyle=C.sunk; ctx.fillRect(sx(-1),Y0,sx(1)-sx(-1),Y1-Y0);
  ctx.fillStyle=C.muted; ctx.font=FONT(10.5,d,0,'m'); ctx.textAlign='center'; ctx.textBaseline='top';
  for(let z=-zm; z<=zm; z++){ const X=sx(z); ctx.strokeStyle=z===0? C.ink : C.line; ctx.lineWidth=(z===0?1.5:1)*d; ctx.beginPath(); ctx.moveTo(X,Y0); ctx.lineTo(X,Y1); ctx.stroke(); ctx.fillText((z>0?'+':'')+z,X,Y1+5*d); }
  ctx.textAlign='right'; ctx.fillText('z',X1,Y1+16*d);
  keys.forEach((k,i)=>{ ctx.fillStyle=C.ink; ctx.font=FONT(11,d); ctx.textAlign='right'; ctx.textBaseline='middle'; let lab=names[k]; while(ctx.measureText(lab).width>lw-8*d&&lab.length>6) lab=lab.slice(0,-2)+'…'; ctx.fillText(lab,X0-6*d,yy(i)); ctx.strokeStyle=C.line; ctx.globalAlpha=.6; ctx.beginPath(); ctx.moveTo(X0,yy(i)); ctx.lineTo(X1,yy(i)); ctx.stroke(); ctx.globalAlpha=1; });
  series.forEach((sr,si)=>{ const main=si===series.length-1, col=sr.col, pts=keys.map((k,i)=>{ const q=sr.rows.find(x=>x.key===k); return q&&isFinite(q.z)? [sx(Math.max(-zm,Math.min(zm,q.z))),yy(i)] : null; });
    ctx.strokeStyle=col; ctx.lineWidth=(main?2:1.6)*d; ctx.setLineDash(sr.open?[5*d,3*d]:[]); ctx.beginPath(); let st=false; pts.forEach(p=>{ if(!p){ st=false; return; } if(st) ctx.lineTo(p[0],p[1]); else { ctx.moveTo(p[0],p[1]); st=true; } }); ctx.stroke(); ctx.setLineDash([]);
    pts.forEach(p=>{ if(!p) return; ctx.beginPath(); ctx.arc(p[0],p[1],(main?4.6:3.6)*d,0,7); if(!sr.open){ ctx.fillStyle=col; ctx.fill(); ctx.strokeStyle=C.surface; ctx.lineWidth=1.5*d; ctx.stroke(); } else { ctx.fillStyle=C.surface; ctx.fill(); ctx.strokeStyle=col; ctx.lineWidth=1.6*d; ctx.stroke(); } }); });
}
function drawProfile(c,rows,prevRows,fixed){ const sr=[]; if(prevRows&&prevRows.length) sr.push({rows:prevRows,col:C.prev,open:true,name:R&&R.PV?R.PV.label:'Anterior'}); sr.push({rows,col:C.accent,name:$('iNombre').value||'Evaluado'}); return drawProfileMulti(c,sr,fixed); }
function phRender(){
  const P=R&&R.P, K=R&&R.K, PP=R&&R.PV? R.PV.P : null, PK=R&&R.PV? R.PV.K : null;
  if(!$('phCharts').dataset.built){ $('phCharts').innerHTML=PH_GROUPS.map(([g,t])=>`<figure><div class="panelhead"><h3>${t}</h3><button class="btn sm" data-png="ph_${g}">PNG</button></div><div class="ech" role="img" id="ph_${g}" aria-label="Perfil Phantom · ${t}"></div></figure>`).join(''); $('phCharts').dataset.built='1'; }
  PH_GROUPS.forEach(([g])=>drawProfile($('ph_'+g),phRows(P,K,g),PP? phRows(PP,PK,g) : null));
}

// =====================================================================
// Gráficos interactivos en pantalla (Apache ECharts)
// Cada función de dibujo original recibe un <canvas>; si recibe un <div class="ech">
// delega aquí. PNG e informes PDF siguen usando el motor canvas original.
// =====================================================================
const EF={sans:'"IBM Plex Sans", sans-serif', mono:'"IBM Plex Mono", monospace'};
const isEch=c=>!!c&&c.tagName!=='CANVAS';
const ECH_RO=typeof ResizeObserver!=='undefined'? new ResizeObserver(es=>es.forEach(e=>{ const el=e.target, w=Math.round(e.contentRect.width);
  if(w>0&&el.__w!==w&&el.__redraw){ el.__w=w; el.__redraw(); } })) : null;
function ech(el,redraw){
  let ch=echarts.getInstanceByDom(el); if(!ch){ ch=echarts.init(el,null,{renderer:'canvas'}); if(ECH_RO) ECH_RO.observe(el); }
  el.__redraw=redraw; el.__w=el.clientWidth; ch.dispatchAction({type:'hideTip'}); ch.resize(); return ch;
}
function echEmpty(el,t){ if(EXPORT_SCALE) return; const ch=ech(el,()=>echEmpty(el,t));
  ch.setOption({series:[],xAxis:[],yAxis:[],grid:[],graphic:[{type:'text',left:'center',top:'middle',silent:true,style:{text:t,fill:C.muted,font:`12.5px ${EF.sans}`}}]},{notMerge:true}); }
const echTip=o=>Object.assign({backgroundColor:C.surface,borderColor:C.line,borderWidth:1,padding:[8,12],textStyle:{color:C.ink,fontFamily:EF.sans,fontSize:12.5},
  extraCssText:'box-shadow:0 8px 24px rgba(0,0,0,.18);border-radius:10px'},o||{});
const echAxis=()=>({axisLine:{show:false},axisTick:{show:false},axisLabel:{color:C.muted,fontFamily:EF.mono,fontSize:10.5},splitLine:{lineStyle:{color:C.line}}});
const tRow=(k,v,col)=>`<span style="color:${col||C.muted}">${k}</span><b style="font-family:${EF.mono};text-align:right">${v}</b>`;
const tBox=(title,col,rows,foot)=>`<div style="min-width:170px"><b style="color:${col||C.ink}">${title}</b><div style="display:grid;grid-template-columns:auto auto;gap:3px 16px;margin-top:6px">${rows.join('')}</div>${foot?`<div style="margin-top:6px;color:${C.muted};font-size:11.5px;max-width:260px;white-space:normal">${foot}</div>`:''}</div>`;

// ---------- 4 · fraccionamiento en 5 componentes ----------
function kerrE(el){
  if(EXPORT_SCALE) return; const K=R&&R.K;
  if(!K||!K.ok) return echEmpty(el, K&&K.missing? 'Faltan medidas para el fraccionamiento' : 'Sin datos');
  const ch=ech(el,()=>kerrE(el)), W=el.clientWidth, narrow=W<560;
  const PK=R.PV&&R.PV.K&&R.PV.K.ok? R.PV.K : null, tot=K.comp.reduce((s,x)=>s+x.kg,0);
  const short=x=>x.name.replace('Masa ','').replace('de ','');
  const cats=K.comp.map(short), pieR=narrow? Math.min(W*0.2,110) : Math.min(W*0.15,118), pieCx=narrow? W*0.24 : Math.max(pieR+14,W*0.19);
  const gridL=pieCx+pieR+34;
  const tipK=(i)=>{ const x=K.comp[i], p=PK&&PK.comp[i]; return tBox(x.name,C[KC[i]],[tRow('Masa',fmt(x.kg,2)+' kg'),tRow('% del peso',fmt(x.pctPeso,1)+' %'),tRow('% estructurado',fmt(x.kg/tot*100,1)+' %')].concat(p?[tRow('Anterior',fmt(p.kg,2)+' kg'),tRow('Δ',sg(x.kg-p.kg,2)+' kg',x.kg-p.kg>=0?C.ok:C.bad)]:[])); };
  const series=[
    {type:'pie',radius:[pieR*0.6,pieR],center:[pieCx,'50%'],avoidLabelOverlap:false,padAngle:1.2,itemStyle:{borderRadius:4,borderColor:C.surface,borderWidth:2},
      // mismos valores que las barras (kg); el % del peso va en el detalle (no suma 100: la masa estructurada difiere del peso)
      label:{show:true,position:'inside',formatter:q=>q.percent>=7?fmt(q.value,1)+' kg':'',color:'#fff',fontWeight:600,fontSize:11,fontFamily:EF.sans},
      emphasis:{scale:true,scaleSize:6,label:{fontSize:12.5}},
      tooltip:{formatter:q=>tipK(q.dataIndex)},
      data:K.comp.map((x,i)=>({name:x.name,value:x.kg,itemStyle:{color:C[KC[i]]}}))},
    {type:'bar',xAxisIndex:0,yAxisIndex:0,barWidth:16,showBackground:true,backgroundStyle:{color:C.sunk,borderRadius:6},
      itemStyle:{borderRadius:6},tooltip:{formatter:q=>tipK(q.dataIndex)},
      label:{show:true,position:'right',distance:8,fontFamily:EF.mono,fontSize:12,fontWeight:600,color:C.ink,
        formatter:q=>{ const p=PK&&PK.comp[q.dataIndex]; return fmt(q.value,1)+' kg'+(p?`  {d|${sg(q.value-p.kg,1)}}`:''); },
        rich:{d:{fontFamily:EF.mono,fontSize:10.5,color:C.muted}}},
      data:K.comp.map((x,i)=>({value:x.kg,itemStyle:{color:C[KC[i]]}}))}];
  if(PK) series.push({type:'scatter',xAxisIndex:0,yAxisIndex:0,z:5,symbol:'rect',symbolSize:[2.5,24],itemStyle:{color:C.ink,opacity:.8},
    tooltip:{formatter:q=>tipK(q.dataIndex)},data:PK.comp.map((x,i)=>[x.kg,i])});
  const mx=Math.max(...K.comp.map(x=>x.kg),...(PK?PK.comp.map(x=>x.kg):[]))*1.28;
  ch.setOption({animationDuration:650,animationEasing:'cubicOut',tooltip:echTip({trigger:'item'}),
    grid:{left:gridL,right:12,top:14,bottom:14,containLabel:true},
    xAxis:{type:'value',max:mx,show:false},
    yAxis:{type:'category',inverse:true,data:cats,axisLine:{show:false},axisTick:{show:false},axisLabel:{color:C.muted,fontFamily:EF.sans,fontSize:11.5,margin:10}},
    graphic:[
      {type:'text',silent:true,x:pieCx,y:el.clientHeight/2-9,style:{text:fmt(K.est,1)+' kg',fill:C.ink,font:`700 ${narrow?15:18}px ${EF.mono}`,align:'center',verticalAlign:'middle'}},
      {type:'text',silent:true,x:pieCx,y:el.clientHeight/2+12,style:{text:'suma de las 5 masas',fill:C.muted,font:`10.5px ${EF.sans}`,align:'center',verticalAlign:'middle'}}],
    series},{notMerge:true});
}

// ---------- 5 · % grasa por ecuación ----------
function eqE(el,list){
  if(EXPORT_SCALE) return; const rows=(list||eqRows()).filter(t=>t.pct!=null);
  if(!rows.length) return echEmpty(el,'Sin ecuaciones aplicables');
  const hh=Math.max(170,56+rows.length*28)+'px'; if(el.style.height!==hh) el.style.height=hh;
  const ch=ech(el,()=>eqE(el,list));
  const kp=R.K&&R.K.ok? R.K.by.adip.pctPeso : null, vals=rows.map(t=>t.pct).concat(kp!=null?[kp]:[]);
  let lo=Math.max(0,Math.floor((Math.min(...vals)-2)/5)*5), hi=Math.ceil((Math.max(...vals)+2)/5)*5;
  const col=t=>t.status==='ok'? C.accent : C.warn;
  const tip=i=>{ const t=rows[i]; return tBox(t.name,col(t),[tRow('% grasa',fmt(t.pct,1)+' %')].concat(t.D!=null?[tRow('Densidad',fmt(t.D,4)+' g·ml⁻¹'),tRow('Conversión',t.conv)]:[]).concat(kp!=null?[tRow('vs adiposa Kerr',sg(t.pct-kp,1)+' pp')]:[]),
    [t.ref?esc(t.ref):'',(t.alerts||[]).length?`<span style="color:${C.warn}">⚠ ${esc(t.alerts.join(' '))}</span>`:''].filter(Boolean).join('<br>')); };
  ch.setOption({animationDuration:600,tooltip:echTip({trigger:'item',confine:true}),
    grid:{left:8,right:44,top:kp!=null?26:10,bottom:36,containLabel:true},
    xAxis:Object.assign(echAxis(),{type:'value',min:lo,max:hi,interval:(hi-lo)>30?10:5,name:'% grasa',nameLocation:'middle',nameGap:26,nameTextStyle:{color:C.muted,fontFamily:EF.mono,fontSize:10.5}}),
    yAxis:{type:'category',inverse:true,data:rows.map(t=>t.name),axisLine:{show:false},axisTick:{show:false},
      axisLabel:{color:C.ink,fontFamily:EF.sans,fontSize:11.5,width:Math.min(260,el.clientWidth*0.42),overflow:'truncate'},
      splitLine:{show:true,lineStyle:{color:C.line,opacity:.5}}},
    series:[
      {type:'bar',barWidth:2,silent:true,itemStyle:{opacity:.35},data:rows.map(t=>({value:t.pct,itemStyle:{color:col(t)}})),
        markLine:kp!=null?{symbol:'none',silent:true,lineStyle:{color:C.adip,width:2,type:[6,4]},label:{formatter:`Adiposa Kerr ${fmt(kp,1)} %`,color:C.adip,fontFamily:EF.sans,fontWeight:600,fontSize:11,position:'start',distance:6},data:[{xAxis:kp}]}:undefined},
      {type:'scatter',z:4,symbolSize:12,data:rows.map((t,i)=>({value:[t.pct,i],itemStyle:{color:col(t),borderColor:C.surface,borderWidth:2}})),
        emphasis:{scale:1.4},tooltip:{formatter:q=>tip(q.dataIndex)},
        label:{show:true,position:'right',distance:8,formatter:q=>fmt(q.value[0],1),color:C.muted,fontFamily:EF.mono,fontSize:11}}]},{notMerge:true});
}

// ---------- somatocarta (evaluación con comparaciones, o evolución con flechas) ----------
function somaReuleaux(){
  const R3=Math.sqrt(3), V=[[-6,-6],[0,12],[6,-6]].map(([X,Y])=>[X,Y/R3]), rad=12, out=[];
  [[1,0,2],[0,2,1],[2,1,0]].forEach(([cI,aI,bI])=>{ const [cx,cy]=V[cI];
    let a=Math.atan2(V[aI][1]-cy,V[aI][0]-cx), b=Math.atan2(V[bI][1]-cy,V[bI][0]-cx), dl=b-a;
    while(dl>Math.PI) dl-=2*Math.PI; while(dl<=-Math.PI) dl+=2*Math.PI;
    for(let k=0;k<=40;k++){ const t=a+dl*k/40; out.push([cx+rad*Math.cos(t),(cy+rad*Math.sin(t))*R3]); } });
  const axes=V.map(([x,y])=>{ const L=Math.hypot(x,y); return [[x,y*R3],[x-x/L*rad,(y-y/L*rad)*R3]]; });
  return {outline:out,axes};
}
function somaE(el,pts,o){
  if(EXPORT_SCALE) return; o=o||{};
  const ch=ech(el,()=>somaE(el,pts,o)), R3=Math.sqrt(3), me=o.mode==='star'? o.center : null;
  let xmn=-10,xmx=10,ymn=-11,ymx=16, xi=2, yi=4;
  if(o.zoom&&pts.length){ const X=pts.map(p=>p.X), Y=pts.map(p=>p.Y), cx=(Math.min(...X)+Math.max(...X))/2, cy=(Math.min(...Y)+Math.max(...Y))/2;
    const hw=Math.max((Math.max(...X)-Math.min(...X))/2+0.8,(Math.max(...Y)-Math.min(...Y))/2/R3+0.8,1.2);   // detalle: encuadre alrededor de las visitas
    xi=hw>3?1:0.5; yi=hw>3?2:1; xmn=Math.floor((cx-hw)/xi)*xi; xmx=Math.ceil((cx+hw)/xi)*xi; ymn=Math.floor((cy-hw*R3)/yi)*yi; ymx=Math.ceil((cy+hw*R3)/yi)*yi; }
  else { pts.forEach(p=>{ xmn=Math.min(xmn,Math.floor(p.X)-1); xmx=Math.max(xmx,Math.ceil(p.X)+1); ymn=Math.min(ymn,Math.floor(p.Y)-1); ymx=Math.max(ymx,Math.ceil(p.Y)+1); });
    if(xmn%2) xmn--; if(xmx%2) xmx++; ymn=Math.floor(ymn/4)*4; ymx=Math.ceil(ymx/4)*4; }
  const LG=o.legend||[], lgRows=LG.length? Math.ceil(LG.length/4) : 0;
  const W=el.clientWidth, H=el.clientHeight, m={l:40,r:16,t:30,b:34+(lgRows? 14+lgRows*18 : 0)};
  const s=Math.min((W-m.l-m.r)/(xmx-xmn),(H-m.t-m.b)/((ymx-ymn)/R3));
  const gw=s*(xmx-xmn), gh=s*(ymx-ymn)/R3, gl=m.l+(W-m.l-m.r-gw)/2, gt=m.t+(H-m.t-m.b-gh)/2;
  const {outline,axes}=somaReuleaux();
  const tip=(p,i)=>{ const ref=me&&p!==me? me : (o.mode==='path'&&i>0? pts[i-1] : null);
    const rows=[tRow('Endomorfia',fmt(p.endo,1),C.adip),tRow('Mesomorfia',fmt(p.meso,1),C.musc),tRow('Ectomorfia',fmt(p.ecto,1),C.osea),tRow('X · Y',fmt(p.X,1)+' · '+fmt(p.Y,1))];
    if(ref){ const SDD=Math.sqrt(3*(p.X-ref.X)**2+(p.Y-ref.Y)**2), SAD=Math.sqrt((p.endo-ref.endo)**2+(p.meso-ref.meso)**2+(p.ecto-ref.ecto)**2);
      rows.push(tRow(me?'SDD vs evaluado':'SDD vs anterior',fmt(SDD,2),SDD>=2?C.warn:null),tRow(me?'SAD vs evaluado':'SAD vs anterior',fmt(SAD,2),SAD>=1?C.warn:null)); }
    return tBox(esc(p.tipName||p.name||''),p.col,rows,p===me&&R&&R.S&&R.S.cls?esc(R.S.cls):''); };
  const series=[
    {type:'custom',silent:true,z:1,clip:true,data:[0],renderItem:(pa,api)=>({type:'polygon',shape:{points:outline.map(p=>api.coord(p))},style:{fill:C.accent,opacity:0.07}})},
    {type:'line',data:outline,showSymbol:false,silent:true,lineStyle:{color:C.ink,width:1.8},z:2},
    ...axes.map(a=>({type:'line',data:a,showSymbol:false,silent:true,lineStyle:{color:C.muted,width:1,type:[4,4]},z:2}))];
  if(me&&o.lines) pts.forEach(p=>{ if(p!==me) series.push({type:'line',data:[[me.X,me.Y],[p.X,p.Y]],showSymbol:false,silent:true,z:3,
    lineStyle:{color:p.col,width:1.4,opacity:.65,type:p.fill===false?[5,3]:[2,3]}}); });
  if(o.mode==='path'&&pts.length>1){ const px=X=>X*s, py=Y=>Y*s/R3;
    series.push({type:'lines',coordinateSystem:'cartesian2d',z:3,silent:true,symbol:['none','arrow'],symbolSize:10,
      data:pts.slice(1).map((p,i)=>{ const a=pts[i], dx=px(p.X)-px(a.X), dy=py(p.Y)-py(a.Y), L=Math.hypot(dx,dy); if(L<18) return null;
        const k0=9/L, k1=11/L; return {coords:[[a.X+(p.X-a.X)*k0,a.Y+(p.Y-a.Y)*k0],[p.X-(p.X-a.X)*k1,p.Y-(p.Y-a.Y)*k1]],lineStyle:{color:p.col,width:2,opacity:.9}}; }).filter(Boolean)}); }
  series.push({type:'scatter',z:5,data:pts.map((p,i)=>({value:[p.X,p.Y],i,
      symbolSize:(p.r||6.5)*2+(p===me?2:0),
      itemStyle:p.fill===false? {color:C.surface,borderColor:p.col,borderWidth:2.4} : {color:p.col,borderColor:C.surface,borderWidth:2,shadowBlur:p===me?10:0,shadowColor:p.col},
      label:p.num? {show:true,formatter:()=>String(p.num),position:'inside',color:'#fff',fontFamily:EF.sans,fontWeight:700,fontSize:11.5}
        : {show:!!p.name,formatter:()=>p.name,position:p===me?'bottom':(o.mode==='path'&&i%2===0?'left':'right'),distance:p===me?12:8,color:p.col,fontFamily:EF.sans,fontWeight:600,fontSize:11.5,
        backgroundColor:C.surface,padding:[2,4],borderRadius:3}})),
    labelLayout:{moveOverlap:'shiftY'},emphasis:{scale:1.35},tooltip:{formatter:q=>tip(pts[q.data.i],q.data.i)}});
  if(me) series.push({type:'effectScatter',z:4,silent:true,data:[[me.X,me.Y]],symbolSize:18,rippleEffect:{scale:2.6,brushType:'stroke',period:3.2},itemStyle:{color:me.col}});
  ch.setOption({animationDuration:700,animationEasing:'cubicOut',tooltip:echTip({trigger:'item'}),
    grid:{left:gl,top:gt,width:gw,height:gh,containLabel:false},
    xAxis:Object.assign(echAxis(),{type:'value',min:xmn,max:xmx,interval:xi,name:'X',nameTextStyle:{color:C.muted,fontFamily:EF.mono}}),
    yAxis:Object.assign(echAxis(),{type:'value',min:ymn,max:ymx,interval:yi,name:'Y',nameTextStyle:{color:C.muted,fontFamily:EF.mono}}),
    series},{notMerge:true});
  const pE=ch.convertToPixel('grid',[-6,-6]), pC=ch.convertToPixel('grid',[6,-6]), pM=ch.convertToPixel('grid',[0,12]), f=`600 11.5px ${EF.sans}`;
  const g=o.zoom? [] : [{type:'text',x:pM[0],y:pM[1]-22,silent:true,style:{text:'MESOMORFIA',fill:C.ink,font:f,align:'center'}},
    {type:'text',x:pE[0]-8,y:pE[1]+4,silent:true,style:{text:'ENDOMORFIA',fill:C.ink,font:f,align:'right'}},
    {type:'text',x:pC[0]+8,y:pC[1]+4,silent:true,style:{text:'ECTOMORFIA',fill:C.ink,font:f,align:'left'}}];
  if(!pts.length&&o.empty) g.push({type:'text',left:'center',top:'middle',silent:true,style:{text:o.empty,fill:C.muted,font:`12.5px ${EF.sans}`}});
  if(lgRows){ const cw=(W-24)/4, y0=H-lgRows*18-6;   // leyenda al pie: número · fecha de cada visita
    LG.forEach((l,i)=>{ const x=12+(i%4)*cw, y=y0+Math.floor(i/4)*18;
      g.push({type:'circle',silent:true,shape:{cx:x+6,cy:y+7,r:6},style:{fill:l.col}},{type:'text',x:x+16,y:y+1,silent:true,style:{text:l.text,fill:C.ink,font:`12px ${EF.sans}`}}); }); }
  ch.setOption({graphic:g});
}

// ---------- perfil de proporcionalidad Phantom ----------
function profileE(el,series,fixed){
  if(EXPORT_SCALE) return;
  const keys=[], names={}; series.slice().reverse().forEach(sr=>sr.rows.forEach(r=>{ if(!names[r.key]){ names[r.key]=r.name; keys.push(r.key); } }));
  if(!keys.length) return echEmpty(el,'Sin datos');
  const hh=(60+keys.length*26)+'px'; if(el.style.height!==hh) el.style.height=hh;
  const ch=ech(el,()=>profileE(el,series,fixed));
  const zs=[].concat(...series.map(sr=>sr.rows.map(r=>r.z))).filter(isFinite), zm=Math.max(3,Math.ceil(Math.max(...zs.map(Math.abs))));
  const zOf=(sr,k)=>{ const q=sr.rows.find(x=>x.key===k); return q&&isFinite(q.z)? q.z : null; };
  const multi=series.length>1;
  ch.setOption({animationDuration:600,
    tooltip:echTip({trigger:'axis',confine:true,axisPointer:{type:'shadow',shadowStyle:{color:C.sunk,opacity:.6}},
      formatter:ps=>{ const k=keys[ps[0].dataIndex]; return tBox(esc(names[k]),C.ink,series.map(sr=>{ const z=zOf(sr,k); return tRow(esc(sr.name||'z'),z==null?'–':(z>0?'+':'')+fmt(z,2),sr.col); })); }}),
    legend:multi?{top:0,left:'center',icon:'circle',itemWidth:9,itemHeight:9,textStyle:{color:C.muted,fontFamily:EF.sans,fontSize:11.5},data:series.map(sr=>sr.name||'')}:{show:false},
    grid:{left:8,right:30,top:multi?30:10,bottom:30,containLabel:true},
    xAxis:Object.assign(echAxis(),{type:'value',min:-zm,max:zm,interval:1,axisLabel:{color:C.muted,fontFamily:EF.mono,fontSize:10.5,formatter:v=>(v>0?'+':'')+v},
      name:'z',nameLocation:'end',nameGap:8,nameTextStyle:{color:C.muted,fontFamily:EF.mono,fontSize:11}}),
    yAxis:{type:'category',inverse:true,data:keys.map(k=>names[k]),axisLine:{show:false},axisTick:{show:false},
      axisLabel:{color:C.ink,fontFamily:EF.sans,fontSize:11.5,width:Math.min(240,el.clientWidth*0.45),overflow:'truncate'},splitLine:{show:true,lineStyle:{color:C.line,opacity:.5}}},
    series:series.map((sr,si)=>{ const main=si===series.length-1;
      return {type:'line',name:sr.name||'',z:main?4:3,connectNulls:false,symbol:'circle',symbolSize:main?10:8,
        lineStyle:{color:sr.col,width:main?2.2:1.7,type:sr.open?[5,3]:'solid'},
        itemStyle:sr.open? {color:C.surface,borderColor:sr.col,borderWidth:1.8} : {color:sr.col,borderColor:C.surface,borderWidth:1.5},
        emphasis:{focus:multi?'series':'none',scale:1.3},
        data:keys.map((k,i)=>{ const z=zOf(sr,k); return z==null? ['-',i] : [Math.max(-zm,Math.min(zm,z)),i]; }),
        markArea:si===0?{silent:true,itemStyle:{color:C.sunk,opacity:.75},data:[[{xAxis:-1},{xAxis:1}]]}:undefined,
        markLine:si===0?{silent:true,symbol:'none',label:{show:false},lineStyle:{color:C.ink,width:1.4,type:'solid'},data:[{xAxis:0}]}:undefined}; })},{notMerge:true});
}

// ---------- evolución de las 5 masas ----------
function cmpMassE(el){
  if(EXPORT_SCALE) return; const E=CMP; if(E.length<2) return;
  const S=[['adip','Adiposa'],['musc','Muscular'],['osea','Ósea'],['resid','Residual'],['piel','Piel']].map(([k,n])=>({k,n,v:E.map(e=>e.K.ok?e.K.by[k].kg:null)}));
  if(![].concat(...S.map(s=>s.v)).some(isF)) return echEmpty(el,'Sin fraccionamiento en estas evaluaciones');
  const ch=ech(el,()=>cmpMassE(el));
  ch.setOption({animationDuration:800,
    tooltip:echTip({trigger:'axis',axisPointer:{type:'line',lineStyle:{color:C.muted,type:[4,4]}},
      formatter:ps=>{ const i=ps[0].dataIndex, e=E[i]; return tBox(esc(e.label),e.col,S.map(s=>{ const v=s.v[i], p=i?s.v[i-1]:null;
        return tRow(s.n,fmt(v,1)+' kg'+(isF(v)&&isF(p)?` <span style="color:${C.muted};font-weight:400">${sg(v-p,1)}</span>`:''),C[s.k]); })); }}),
    grid:{left:8,right:110,top:24,bottom:8,containLabel:true},
    xAxis:{type:'category',boundaryGap:true,data:E.map(e=>fdate(e.date)),axisLine:{lineStyle:{color:C.line}},axisTick:{show:false},
      axisLabel:{fontFamily:EF.mono,fontSize:10.5,margin:12,color:(v,i)=>E[i]?E[i].col:C.muted}},
    yAxis:Object.assign(echAxis(),{type:'value',name:'kg',nameTextStyle:{color:C.muted,fontFamily:EF.mono,align:'right'},scale:false}),
    series:S.map(s=>({type:'line',name:s.n,data:s.v,connectNulls:false,symbol:'circle',symbolSize:8,smooth:0.15,
      lineStyle:{color:C[s.k],width:2.6},itemStyle:{color:C[s.k],borderColor:C.surface,borderWidth:1.5},
      emphasis:{focus:'series'},
      endLabel:{show:true,formatter:q=>`${s.n} ${fmt(q.value,1)}`,color:C[s.k],fontFamily:EF.sans,fontWeight:600,fontSize:11,distance:8},
      labelLayout:{moveOverlap:'shiftY'}}))},{notMerge:true});
}

// ---------- PNG de un gráfico ECharts: se dibuja con el motor canvas original ----------
function exportCanvasFor(id,el){
  const t=document.createElement('canvas'); t.style.cssText=`position:fixed;left:-9999px;top:0;width:${Math.max(320,el.clientWidth)}px;height:${Math.max(160,el.clientHeight)}px`;
  document.body.appendChild(t); let m;
  if(id==='cKerr') drawKerr(t); else if(id==='cEq') drawEq(t); else if(id==='cSoma') drawSoma(t);
  else if(id==='cmpMass') drawCmpMass(t); else if(id==='cmpSoma'){ const P=cmpSomaPts(); drawSomaCore(t,P,{mode:'path',legend:cmpSomaLegend(P),zoom:CMP_SZ}); }
  else if((m=id.match(/^ph_(\w+)$/))){ const g=m[1]; drawProfile(t,phRows(R.P,R.K,g),R.PV? phRows(R.PV.P,R.PV.K,g) : null); }
  else if((m=id.match(/^cph_(\w+)$/))) drawProfileMulti(t,cmpPhSeries(m[1]));
  setTimeout(()=>t.remove(),0); return t;
}

// ---------- render de resultados ----------
function kpi(lab,val,sub,col){ return `<div class="kpi" style="--c:${col}"><span>${lab}</span><b>${val}</b><i>${sub||''}</i></div>`; }
function render(){
  readColors();
  const {V,K,S,P,T,L,F,I,PV}=R;
  // 5 componentes
  if(K.ok){ const PK=PV&&PV.K&&PV.K.ok? PV.K : null;
    $('kKpis').innerHTML=kpi('Masa adiposa',fmt(K.by.adip.kg,1)+' kg',fmt(K.by.adip.pctPeso,1)+' % del peso',C.adip)+kpi('Masa muscular',fmt(K.by.musc.kg,1)+' kg',fmt(K.by.musc.pctPeso,1)+' % del peso',C.musc)+kpi('Índice músculo/óseo',fmt(K.by.musc.kg/K.by.osea.kg,2),'kg músculo por kg hueso',C.osea)+kpi('Diferencia de peso',sg(K.difPct,2)+' %',(K.valid?'válido (≤ ±5 %)':'fuera de ±5 %'),K.valid?C.ok:C.bad);
    $('kTable').innerHTML=`<thead><tr><th>Componente</th><th class="num">kg</th><th class="num">% peso</th><th class="num">kg·m⁻²</th><th class="num">z Phantom</th>${PK?'<th class="num">Δ kg</th>':''}</tr></thead><tbody>`+
      K.comp.map((x,i)=>`<tr><td><i style="background:var(--${KC[i]})"></i>${x.name}</td><td class="num">${fmt(x.kg,2)}</td><td class="num">${fmt(x.pctPeso,1)}</td><td class="num">${fmt(x.idx,2)}</td><td class="num">${x.z!=null?fmt(x.z,2):'–'}</td>${PK?`<td class="num">${sg(x.kg-PK.comp[i].kg,2)}</td>`:''}</tr>`+(x.sub? x.sub.map(s=>`<tr class="subr"><td style="padding-left:24px">· ${s[0]}</td><td class="num">${fmt(K.ajustado? s[1]-K.dif*(s[1]/K.est) : s[1],2)}</td><td></td><td></td><td class="num">${fmt(s[2],2)}</td>${PK?'<td></td>':''}</tr>`).join('') : '')).join('')+
      `<tr class="tot"><td>Peso estructurado</td><td class="num">${fmt(K.ajustado? V.peso : K.est,2)}</td><td class="num">${fmt((K.ajustado?V.peso:K.est)/V.peso*100,1)}</td><td></td><td></td>${PK?'<td></td>':''}</tr><tr><td>Peso bruto</td><td class="num">${fmt(V.peso,2)}</td><td></td><td></td><td></td>${PK?`<td class="num">${PREV&&PREV.V&&isF(PREV.V.peso)?sg(V.peso-PREV.V.peso,2):''}</td>`:''}</tr><tr><td>Diferencia (estructurado − bruto)</td><td class="num">${sg(K.dif,2)}</td><td class="num${K.valid?'':' bad'}">${sg(K.difPct,2)}</td><td colspan="${PK?3:2}">${K.valid?'<span class="chip ok">válido</span>':'<span class="chip warn">fuera de ±5 %</span>'}</td></tr></tbody>`;
    $('kNote').innerHTML=`${K.ajustado?'Masas ajustadas: la diferencia de '+sg(K.dif,2)+' kg se repartió en proporción a cada masa. ':''}Kerr (1988) es un modelo anatómico validado con disección de cadáveres (estudio de Bruselas). La compresibilidad del tejido adiposo bajo el calibre es su principal fuente de error: tiende a subestimar la masa adiposa en mujeres y a sobrestimarla en hombres deportistas. Se acepta una diferencia de hasta ±5 % entre el peso estructurado y el peso bruto.`;
    $('kLeg').innerHTML=K.comp.map((x,i)=>`<span style="color:var(--${KC[i]})">${x.name.replace('Masa ','').replace('de ','')}</span>`).join('')+(PK?'<span style="color:var(--ink)">┆ anterior</span>':'');
    const c=K.corr,k=170.18/V.talla;
    $('kSteps').innerHTML=[
      `<div class="step"><p><b>Escala Phantom.</b> k = 170,18 / estatura = <code>${fmt(k,4)}</code>; la masa residual se escala por la talla sentado: k<sub>s</sub> = 89,92 / ${fmt(V.sentado,1)} = <code>${fmt(89.92/V.sentado,4)}</code>. Cada masa: M = (z · s + P) / k³.</p></div>`,
      `<div class="step"><p><b>Adiposa.</b> Σ6 pliegues = ${fmt(K.sums.s6,1)} mm; z = (Σ6 · k − 116,41) / 34,79 = ${fmt(K.by.adip.z,3)}; M = (z · 5,85 + 25,6) / k³.</p></div>`,
      `<div class="step"><p><b>Muscular.</b> Perímetros corregidos (perímetro − π · pliegue / 10): brazo relajado ${fmt(c.brazo,2)}, antebrazo ${fmt(V.ant,1)}, tórax ${fmt(c.torax,2)}, muslo (1 cm glúteo) ${fmt(c.muslo,2)}, pantorrilla ${fmt(c.pant,2)} cm; Σ = ${fmt(K.sums.sM,2)}; z = (Σ · k − 207,21) / 13,74 = ${fmt(K.by.musc.z,3)}; M = (z · 5,4 + 24,5) / k³.</p></div>`,
      `<div class="step"><p><b>Residual.</b> Tórax AP + tórax transverso + cintura corregida (${fmt(c.cintura,2)}) = ${fmt(K.sums.sR,2)} cm; z = (Σ · k<sub>s</sub> − 109,35) / 7,08 = ${fmt(K.by.resid.z,3)}; M = (z · 1,24 + 6,1) / k<sub>s</sub>³.</p></div>`,
      `<div class="step"><p><b>Ósea.</b> Cabeza (sin escalar): z = (perímetro cefálico − 56) / 1,44; M = z · 0,18 + 1,20. Cuerpo: biacromial + biiliocrestídeo + 2 · húmero + 2 · fémur = ${fmt(K.sums.sB,2)} cm; z = (Σ · k − 98,88) / 5,33; M = (z · 1,34 + 6,7) / k³.</p></div>`,
      `<div class="step"><p><b>Piel.</b> Superficie corporal = ${fmt(K.bsa,3)} m² (constante ${R.sexo==='M'?'68,308':'73,704'} · peso^0,425 · estatura^0,725 / 10 000); M = superficie · grosor (${R.sexo==='M'?'2,07':'1,96'} mm) · 1,05.</p></div>`].join('');
  } else { $('kKpis').innerHTML=''; $('kTable').innerHTML=`<tbody><tr><td class="note">${K.missing? missTxt(K.missing) : 'Sin datos.'}</td></tr></tbody>`; $('kNote').textContent=''; $('kLeg').innerHTML=''; $('kSteps').innerHTML=''; }
  $('iTable').innerHTML=I.length? '<tbody>'+I.map(x=>`<tr><td>${x.name}</td><td class="num">${fmt(x.v,['icc','ict','imo','iam'].includes(x.k)?2:x.k==='sc'?3:1)} ${x.unit}</td></tr>`).join('')+'</tbody>' : '<tbody><tr><td class="note">Sin datos.</td></tr></tbody>';
  // ecuaciones
  const showNa=$('oShowNa').checked, TT=T.filter(t=>showNa||t.status!=='na');
  const chip=t=>t.status==='ok'?'<span class="chip ok">aplicable</span>':t.status==='warn'?'<span class="chip warn">con alerta</span>':'<span class="chip na">no aplicable</span>';
  $('eqTable').innerHTML=`<thead><tr><th>Ecuación</th><th class="num">% grasa</th><th class="num">kg grasa</th><th class="num">MLG kg</th><th class="num">Densidad</th><th>Estado</th><th>Población y alertas</th></tr></thead><tbody>`+
    (TT.map(t=>`<tr><td>${esc(t.name)}</td><td class="num">${fmt(t.pct,1)}</td><td class="num">${fmt(t.fatKg,1)}</td><td class="num">${fmt(t.ffmKg,1)}</td><td class="num">${t.D!=null?fmt(t.D,4)+' <small>'+t.conv+'</small>':'–'}</td><td>${chip(t)}</td><td class="wrap">${esc(t.popTxt)}${t.note?' ('+esc(t.note)+')':''}${t.alerts.length?'<br><b style="color:var(--warn)">'+t.alerts.map(esc).join(' ')+'</b>':''}</td></tr>`).join('')||'<tr><td colspan="7" class="note">Sin ecuaciones con estos datos.</td></tr>')+'</tbody>';
  const om=[];
  if(L.ok) om.push(`<tr><td>Masa muscular esquelética · Lee et al. (2000)</td><td class="num">${fmt(L.smm,1)} kg</td><td class="num">${fmt(L.pct,1)} % del peso</td><td class="wrap">Adultos no obesos de 20 a 81 años; perímetros corregidos de brazo, muslo medio y pantorrilla.${L.alerts.length?'<br><b style="color:var(--warn)">'+L.alerts.join(' ')+'</b>':''}</td></tr>`);
  else om.push(`<tr><td>Masa muscular esquelética · Lee et al. (2000)</td><td colspan="3" class="note">${missTxt(L.missing)}</td></tr>`);
  if(F.ok) om.push(`<tr><td>4 componentes · De Rose y Guimarães (1980)</td><td class="num">${fmt(F.musc,1)} kg músc.</td><td class="num">${fmt(F.grasa,1)} grasa · ${fmt(F.osea,1)} ósea · ${fmt(F.resid,1)} residual</td><td class="wrap">Grasa de Faulkner (${fmt(F.pctG,1)} %), hueso de Rocha (1975), residual de Würch (${R.sexo==='M'?'24,1':'20,9'} % del peso) y músculo por diferencia.</td></tr>`);
  else om.push(`<tr><td>4 componentes · De Rose y Guimarães (1980)</td><td colspan="3" class="note">${missTxt(F.missing)}</td></tr>`);
  $('omTable').innerHTML='<tbody>'+om.join('')+'</tbody>';
  // somatotipo
  if(S.ok){ $('sKpis').innerHTML=kpi('Endomorfia',fmt(S.endo,1),'adiposidad relativa',C.adip)+kpi('Mesomorfia',fmt(S.meso,1),'robustez musculoesquelética',C.musc)+kpi('Ectomorfia',fmt(S.ecto,1),'linealidad relativa',C.c1)+kpi('Somatocarta','X '+fmt(S.X,1)+' · Y '+fmt(S.Y,1),S.cls,C.accent);
    const ps=PV&&PV.S&&PV.S.ok? PV.S : null;
    $('sNote').innerHTML=`Clasificación: <b>${S.cls}</b> (13 categorías de Carter y Heath, 1990). Índice ponderal (HWR) ${fmt(S.hwr,2)}.${ps?` Respecto de la evaluación anterior (${fmt(ps.endo,1)}–${fmt(ps.meso,1)}–${fmt(ps.ecto,1)}): SDD ${fmt(A.sdd(S,ps),2)} · SAD ${fmt(A.sad(S,ps),2)}.`:''}`;
    $('sSteps').innerHTML=[`<div class="step"><p><b>Endomorfia</b> = −0,7182 + 0,1451·X − 0,00068·X² + 0,0000014·X³, con X = (tríceps + subescapular + supraespinal) · 170,18 / estatura = <code>${fmt(S.X3,2)}</code> mm.</p></div>`,
      `<div class="step"><p><b>Mesomorfia</b> = 0,858·húmero + 0,601·fémur + 0,188·(brazo flexionado − tríceps/10) + 0,161·(pantorrilla − pliegue pantorrilla/10) − 0,131·estatura + 4,5.</p></div>`,
      `<div class="step"><p><b>Ectomorfia</b>: HWR = estatura / ∛masa = ${fmt(S.hwr,2)}. Si HWR ≥ 40,75: 0,732·HWR − 28,58; si 38,25 < HWR < 40,75: 0,463·HWR − 17,63; si HWR ≤ 38,25: 0,1.</p></div>`,
      `<div class="step"><p><b>Somatocarta</b>: X = ecto − endo; Y = 2·meso − (endo + ecto). SDD = √(3·ΔX² + ΔY²); SAD = √(Δendo² + Δmeso² + Δecto²).</p></div>`].join(''); }
  else { $('sKpis').innerHTML=''; $('sNote').textContent=S.missing? missTxt(S.missing) : ''; $('sSteps').innerHTML=''; }
  updateComps();
  // Phantom
  if(P.ok){ const PP=PV&&PV.P&&PV.P.ok? PV.P : null; const gname=Object.fromEntries(A.GROUPS.map(g=>[g.id,g.name]));
    let last=''; $('phTable').innerHTML=`<thead><tr><th>Variable</th><th class="num">Medida</th><th class="num">Proporcional</th><th class="num">Phantom P (s)</th><th class="num">z</th>${PP?'<th class="num">z anterior</th>':''}</tr></thead><tbody>`+P.rows.map(r=>{ const g=r.group!==last? `<tr class="grp"><td colspan="${PP?6:5}">${gname[r.group]}</td></tr>` : ''; last=r.group; const q=PP&&PP.rows.find(x=>x.key===r.key);
      return g+`<tr><td>${r.name}</td><td class="num">${fmt(r.v,1)} ${r.unit}</td><td class="num">${fmt(r.prop,2)}</td><td class="num">${fmt(r.P,2)} (${fmt(r.s,2)})</td><td class="num">${sg(r.z,2)}</td>${PP?`<td class="num">${q?sg(q.z,2):'–'}</td>`:''}</tr>`; }).join('')+'</tbody>'; }
  else $('phTable').innerHTML='<tbody><tr><td class="note">Falta la estatura.</td></tr></tbody>';
  draw();
}
function draw(){ if(!R) return; drawKerr($('cKerr')); drawEq($('cEq')); drawSoma($('cSoma')); phRender(); if(typeof drawCompare==='function') drawCompare(); }

// ---------- PNG ----------
function png(id,title){
  if($(id)&&$(id).__draw){ pngEch(id,title); return; }
  const root=document.documentElement, prev=root.getAttribute('data-theme'); root.setAttribute('data-theme','light'); readColors(); EXPORT_SCALE=3; draw();
  const c=isEch($(id))? exportCanvasFor(id,$(id)) : $(id), pad=54, head=110, foot=60, o=document.createElement('canvas'); o.width=c.width+2*pad; o.height=c.height+head+foot; const g=o.getContext('2d');
  g.fillStyle='#FFFFFF'; g.fillRect(0,0,o.width,o.height); g.fillStyle=C.ink; g.textBaseline='top'; g.font='600 45px "IBM Plex Sans", sans-serif'; g.fillText(title,pad,36);
  g.drawImage(c,pad,head); g.fillStyle=C.muted; g.font='30px "IBM Plex Sans", sans-serif'; g.fillText(($('iNombre').value||'')+' · Calculadora cineantropométrica',pad,c.height+head+16);
  EXPORT_SCALE=0; if(prev==null) root.removeAttribute('data-theme'); else root.setAttribute('data-theme',prev); readColors(); draw();
  o.toBlob(b=>{ if(b) saveFile(id+'_'+slug($('iNombre').value)+'.png',b); },'image/png');
}
const PNGT={cKerr:'Fraccionamiento en 5 componentes',cEq:'Porcentaje de grasa según ecuación',cSoma:'Somatocarta',pfGrowthE:'IMC para la edad · OMS 2007',cmpGrowthE:'Crecimiento: IMC para la edad (OMS 2007)'}; PH_GROUPS.forEach(([g,t])=>PNGT['ph_'+g]='Perfil Phantom · '+t);
document.addEventListener('click',e=>{ const b=e.target.closest('[data-png]'); if(b) png(b.dataset.png,PNGT[b.dataset.png]||''); });

// ---------- CSV ----------
$('dlCsv').addEventListener('click',()=>{ if(!R){ toast('Aún no hay resultados.'); return; }
  const n2=(v,d)=>v==null||!isFinite(v)? '' : v.toFixed(d).replace('.',','), L=[];
  L.push('# Calculadora cineantropométrica · '+($('iNombre').value||'')+' · '+($('iFecha').value||''));
  L.push('Seccion;Variable;Valor;Unidad;Detalle');
  ALLV.forEach(k=>{ const m=M[k]||[], r=A.replicate(m,tolOf(k)); if(r.final!=null) L.push(['Medida',A.VAR[k].name,n2(r.final,2),A.VAR[k].unit,`M1 ${n2(m[0],2)} | M2 ${n2(m[1],2)} | M3 ${n2(m[2],2)} | ETM% ${n2(r.temPct,2)}`].join(';')); });
  if(R.K.ok){ R.K.comp.forEach(x=>L.push(['5 componentes',x.name,n2(x.kg,2),'kg',`${n2(x.pctPeso,1)} % · z ${n2(x.z,2)}`].join(';'))); L.push(['5 componentes','Diferencia peso estructurado',n2(R.K.difPct,2),'%',R.K.valid?'valido':'fuera de 5 %'].join(';')); }
  R.T.filter(t=>t.pct!=null).forEach(t=>L.push(['Ecuacion',t.name,n2(t.pct,1),'% grasa',t.alerts.join(' ').replace(/;/g,',')].join(';')));
  if(R.S.ok) ['endo','meso','ecto','X','Y'].forEach(k=>L.push(['Somatotipo',k,n2(R.S[k],2),'',k==='endo'?R.S.cls:''].join(';')));
  if(R.P.ok) R.P.rows.forEach(r=>L.push(['Phantom z',r.name,n2(r.z,2),'',''].join(';')));
  R.I.forEach(x=>L.push(['Indice',x.name,n2(x.v,3),x.unit,''].join(';')));
  saveFile(`resultados_${slug($('iNombre').value)}.csv`,'﻿'+L.join('\r\n')); });

// ---------- reporte ----------
function snapshots(){
  const root=document.documentElement, prev=root.getAttribute('data-theme'); root.setAttribute('data-theme','light'); readColors(); EXPORT_SCALE=2;
  const off=(wpx,hpx,fn)=>{ const c=document.createElement('canvas'); c.style.cssText=`position:fixed;left:-9999px;top:0;width:${wpx}px;height:${hpx}px`; document.body.appendChild(c); fn(c); const u=c.toDataURL('image/png'); c.remove(); return u; };
  const out={C:Object.assign({},C)};
  out.kerr= R.K.ok? off(700,250,c=>drawKerr(c)) : null;
  const eqs=R.T.filter(t=>t.pct!=null); out.eqN=eqs.length; out.eq= eqs.length? off(700,Math.max(150,40+eqs.length*21),c=>drawEq(c,eqs)) : null;
  out.soma= R.S.ok? off(560,500,c=>drawSoma(c)) : null;
  const PP=R.PV? R.PV.P : null, PK=R.PV? R.PV.K : null;
  out.ph=PH_GROUPS.map(([g,t])=>{ const rows=phRows(R.P,R.K,g); return rows.length? {t,img:off(340,40+rows.length*19,c=>drawProfile(c,rows,PP?phRows(PP,PK,g):null,true)),n:rows.length} : null; }).filter(Boolean);
  EXPORT_SCALE=0; if(prev==null) root.removeAttribute('data-theme'); else root.setAttribute('data-theme',prev); readColors(); draw();
  return out;
}
const REPORT_CSS=`.rp .grt td:first-child{white-space:nowrap}.rp .grt td{white-space:normal;vertical-align:top}.rp table.pft{table-layout:fixed}.rp .pft td{white-space:normal;vertical-align:top}.rp .pft td.n{white-space:nowrap}.rp .pft th:nth-child(1){width:42%}.rp .pft th:nth-child(2){width:15%}.rp .pft th:nth-child(4){width:18%}.rp{width:794px;height:1123px;background:#fff;color:#15202E;font-family:'IBM Plex Sans',Arial,sans-serif;font-size:12px;line-height:1.4;padding:36px 46px 60px;box-sizing:border-box;position:relative;overflow:hidden;display:flex;flex-direction:column;gap:10px}
.rp *{box-sizing:border-box}.rp h1{font-family:'Source Serif 4',Georgia,serif;font-size:25px;line-height:1.15;margin:0;color:#13233F}.rp h2{font-family:'Source Serif 4',Georgia,serif;font-size:16px;margin:0;color:#13233F}
.rp .top{display:flex;justify-content:space-between;align-items:center;border-bottom:2px solid #13233F;padding-bottom:8px;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:#556273}.rp .top b{color:#13233F}.rp .top .br{display:flex;align-items:center;gap:12px}.rp .top img{height:38px;width:auto;max-width:170px;display:block}
.rp .info{display:grid;grid-template-columns:repeat(4,1fr);gap:6px 14px;background:#F1F4F7;border-radius:8px;padding:10px 12px}.rp .info div{display:flex;flex-direction:column}.rp .info span{font-size:9.5px;text-transform:uppercase;letter-spacing:.06em;color:#556273}.rp .info b{font-size:12px;font-weight:600}
.rp .kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}.rp .kpi{border:1px solid #D5DCE4;border-radius:8px;padding:7px 10px;border-top:4px solid var(--c)}.rp .kpi span{font-size:10px;color:#556273;text-transform:uppercase;letter-spacing:.05em}.rp .kpi b{display:block;font-family:'IBM Plex Mono',monospace;font-size:18px;font-weight:600;margin-top:2px}.rp .kpi i{font-style:normal;font-size:10.5px;color:#556273}
.rp img{display:block;width:100%}.rp table{border-collapse:collapse;width:100%;font-size:10.8px}.rp th{font-size:9px;text-transform:uppercase;letter-spacing:.04em;color:#556273;text-align:left;padding:3px 6px;border-bottom:1px solid #9AA7B6}.rp th.n{text-align:right}.rp td{padding:2.5px 6px;border-bottom:1px solid #E2E7ED;vertical-align:top}.rp td.n{font-family:'IBM Plex Mono',monospace;text-align:right;white-space:nowrap}.rp td i{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:6px}
.rp tr.g td{background:#F1F4F7;font-size:8.8px;text-transform:uppercase;letter-spacing:.05em;color:#556273;font-weight:600}.rp tr.t td{font-weight:600;border-top:1.5px solid #9AA7B6}.rp tr.s td{color:#556273;font-size:10px}
.rp ul{margin:0;padding-left:18px;display:flex;flex-direction:column;gap:3px}.rp .note{font-size:9.8px;color:#556273;line-height:1.4;margin:0}.rp .foot{position:absolute;left:46px;right:46px;bottom:16px;display:flex;justify-content:space-between;font-size:9.3px;color:#7A8796;border-top:1px solid #E2E7ED;padding-top:6px}
.rp table.mt2 td,.rp table.mt2 th{padding:2px 3px;font-size:9.6px}.rp table.mt2 th{font-size:8.2px}.rp .two{display:grid;grid-template-columns:1fr 1fr;gap:12px;align-items:start}.rp .two>div{display:flex;flex-direction:column;gap:8px}.rp .box{background:#F1F4F7;border-radius:8px;padding:9px 12px}
.rp .ok{color:#2F7D32;font-weight:600}.rp .warn{color:#9A3412;font-weight:600}.rp .na{color:#7A8796}.rp td.al{font-size:9.6px;color:#556273;white-space:normal}
.rp .phg{display:grid;grid-template-columns:1fr 1fr;gap:10px 16px;align-items:start}.rp .phg figure{margin:0;display:flex;flex-direction:column;gap:3px}.rp .phg h3{margin:0;font-size:11.5px;color:#13233F}
.rp .cmt{flex:1;min-height:70px;border:1px solid #D5DCE4;border-radius:8px;padding:6px 14px 0;display:flex;flex-direction:column;overflow:hidden}.rp .cmt .txt{white-space:pre-wrap;font-size:12px;line-height:1.55;padding:4px 0 6px}.rp .cmt .ln{flex:none;height:26px;border-bottom:1px solid #DDE3EA}`;
const REFS=['Carter JEL, Heath BH. Somatotyping: development and applications. Cambridge University Press; 1990.',
  'Kerr DA. An anthropometric method for fractionation of skin, adipose, bone, muscle and residual tissue masses in males and females age 6 to 77 years [tesis de maestría]. Simon Fraser University; 1988.',
  'Ross WD, Wilson NC. A stratagem for proportional growth assessment. Acta Paediatr Belg. 1974;28(Suppl):169‑182.',
  'Ross WD, Marfell-Jones MJ. Kinanthropometry. En: MacDougall JD, Wenger HA, Green HJ, eds. Physiological testing of the high-performance athlete. Human Kinetics; 1991:223‑308.',
  'Esparza-Ros F, Vaquero-Cristóbal R, Marfell-Jones M. International Standards for Anthropometric Assessment. ISAK; 2019.',
  'Perini TA, de Oliveira GL, Ornellas JS, de Oliveira FP. Cálculo do erro técnico de medição em antropometria. Rev Bras Med Esporte. 2005;11(1):81‑85.',
  'Siri WE. Body composition from fluid spaces and density. En: Brozek J, Henschel A, eds. Techniques for measuring body composition. National Academy of Sciences; 1961:223‑244.',
  'Lee RC, Wang Z, Heo M, et al. Total-body skeletal muscle mass: development and cross-validation of anthropometric prediction models. Am J Clin Nutr. 2000;72(3):796‑803.'];
const EQREF={'Durnin y Womersley, 1974':'Durnin JVGA, Womersley J. Br J Nutr. 1974;32(1):77‑97','Withers et al., 1987':'Withers RT, Craig NP, Bourdon PC, Norton KI. Eur J Appl Physiol. 1987;56(2):191‑200','Withers et al., 1987b':'Withers RT, Whittingham NO, Norton KI, et al. Eur J Appl Physiol. 1987;56(2):169‑180',
  'Sloan, 1967':'Sloan AW. J Appl Physiol. 1967;23(3):311‑315','Sloan et al., 1962':'Sloan AW, Burt JJ, Blyth CS. J Appl Physiol. 1962;17:967‑970','Jackson et al., 1980':'Jackson AS, Pollock ML, Ward A. Med Sci Sports Exerc. 1980;12(3):175‑182','Yuhasz, 1974':'Yuhasz MS. Physical fitness manual. University of Western Ontario; 1974',
  'Carter, 1982':'Carter JEL, ed. Physical structure of Olympic athletes. Part I. Karger; 1982','Faulkner, 1968':'Faulkner JA. En: Falls HB, ed. Exercise physiology. Academic Press; 1968:415‑446','Evans et al., 2005':'Evans EM, Rowe DA, Misic MM, et al. Med Sci Sports Exerc. 2005;37(11):2006‑2011','Slaughter et al., 1988':'Slaughter MH, Lohman TG, Boileau RA, et al. Hum Biol. 1988;60(5):709‑723'};
function buildReport(){
  if(!R||!(R.K.ok||R.S.ok||R.P.ok||R.PF)) return null;
  const SEC=secInd(), S=snapshots(), C2=S.C, V=R.V, K=SEC.indexOf('kerr')>=0? R.K : {ok:false,missing:null}, SO=R.S, info=getInfo();
  const name=info.iNombre||'—', fecha=info.iFecha? info.iFecha.split('-').reverse().join('-') : '—';
  const sexo=info.iSexo==='M'?'Masculino':info.iSexo==='F'?'Femenino':'—', edad=num(info.iEdad);
  const NP=6, head=rHead('Informe cineantropométrico',`${name} · ${fecha}`);
  const FOOTT='Protocolo ISAK. Las estimaciones dependen del modelo y de la técnica de medición.', foot=()=>'\u0000FOOT\u0000';
  const kp=(lab,val,sub,col)=>`<div class="kpi" style="--c:${col}"><span>${lab}</span><b>${val}</b><i>${sub}</i></div>`;
  const PK=R.PV&&R.PV.K&&R.PV.K.ok? R.PV.K : null;
  // página 1: datos y composición
  const kRows= K.ok? K.comp.map((x,i)=>`<tr><td><i style="background:${C2[KC[i]]}"></i>${x.name}</td><td class="n">${fmt(x.kg,2)}</td><td class="n">${fmt(x.pctPeso,1)}</td><td class="n">${fmt(x.idx,2)}</td><td class="n">${x.z!=null?fmt(x.z,2):'–'}</td>${PK?`<td class="n">${sg(x.kg-PK.comp[i].kg,2)}</td>`:''}</tr>`+(x.sub?x.sub.map(s=>`<tr class="s"><td style="padding-left:22px">· ${s[0]}</td><td class="n">${fmt(K.ajustado? s[1]-K.dif*(s[1]/K.est) : s[1],2)}</td><td></td><td></td><td class="n">${fmt(s[2],2)}</td>${PK?'<td></td>':''}</tr>`).join(''):'')).join('')
    +`<tr class="t"><td>Peso estructurado</td><td class="n">${fmt(K.ajustado?V.peso:K.est,2)}</td><td colspan="${PK?4:3}"></td></tr><tr><td>Peso bruto</td><td class="n">${fmt(V.peso,2)}</td><td colspan="${PK?4:3}"></td></tr><tr><td>Diferencia</td><td class="n">${sg(K.dif,2)} kg</td><td class="n">${sg(K.difPct,2)} %</td><td colspan="${PK?3:2}" class="${K.valid?'ok':'warn'}">${K.valid?'válido (≤ ±5 %)':'fuera de ±5 %'}</td></tr>` : '';
  const idxSel=['imc','s6','s8','icc','ict','imo','iam','imm','iad','cor'];
  const I=R.I.filter(x=>idxSel.includes(x.k));
  const p1=`<section class="rp">${head}<h1>Informe cineantropométrico</h1>
    <div class="info"><div><span>Evaluado</span><b>${esc(name)}</b></div><div><span>Fecha</span><b>${esc(fecha)}</b></div><div><span>Sexo · edad</span><b>${sexo}${edad!=null?' · '+fmt(edad,1)+' años':''}</b></div><div><span>Clasificación</span><b>${esc(clasResumen(info)||'—')}</b></div>
      <div><span>Masa corporal</span><b>${fmt(V.peso,1)} kg</b></div><div><span>Estatura</span><b>${fmt(V.talla,1)} cm</b></div><div><span>Talla sentado</span><b>${fmt(V.sentado,1)} cm</b></div><div><span>Antropometrista</span><b>${esc(info.iEval||'—')}${info.iNivel?' · ISAK '+esc(info.iNivel):''}</b></div></div>
    ${K.ok?`<div class="kpis">${kp('Masa adiposa',fmt(K.by.adip.kg,1)+' kg',fmt(K.by.adip.pctPeso,1)+' % del peso',C2.adip)}${kp('Masa muscular',fmt(K.by.musc.kg,1)+' kg',fmt(K.by.musc.pctPeso,1)+' % del peso',C2.musc)}${kp('Σ 6 pliegues',fmt(R.I.find(x=>x.k==='s6')?.v,1)+' mm','tríceps a pantorrilla',C2.osea)}${kp('Somatotipo',SO.ok?fmt(SO.endo,1)+'–'+fmt(SO.meso,1)+'–'+fmt(SO.ecto,1):'–',SO.ok?SO.cls:'',C2.accent)}</div>`:''}
    ${K.ok?'<h2>Fraccionamiento en 5 componentes (Kerr, 1988)</h2>':''}
    ${K.ok&&S.kerr?`<img src="${S.kerr}" alt="Fraccionamiento en 5 componentes">`:''}
    ${K.ok?`<table><thead><tr><th>Componente</th><th class="n">kg</th><th class="n">% peso</th><th class="n">kg·m⁻²</th><th class="n">z Phantom</th>${PK?'<th class="n">Δ kg vs anterior</th>':''}</tr></thead><tbody>${kRows}</tbody></table>`:`<p class="note">${K.missing?missTxt(K.missing):''}</p>`}
    ${K.ok?`<p class="note">${K.ok&&K.ajustado?'Masas ajustadas proporcionalmente al peso bruto. ':''}Modelo anatómico validado con disección de cadáveres; la compresibilidad del tejido adiposo es su principal fuente de error (tiende a subestimar la masa adiposa en mujeres y a sobrestimarla en hombres deportistas). La masa adiposa incluye lípidos, agua y tejido conectivo: no equivale al % de grasa de los modelos de 2 componentes.${PK?' Δ: diferencia con '+esc(R.PV.label)+'.':''}</p>`:''}
    ${I.length?`<h2>Índices</h2><table><tbody>${I.reduce((a,x,i)=>{ if(i%2===0) a.push([]); a[a.length-1].push(x); return a; },[]).map(p=>'<tr>'+p.map(x=>`<td>${x.name}</td><td class="n">${fmt(x.v,['icc','ict','imo','iam'].includes(x.k)?2:x.k==='sc'?3:1)} ${x.unit}</td>`).join('')+'</tr>').join('')}</tbody></table>`:''}
    ${foot()}</section>`;
  // página 2: ecuaciones
  const eqs=R.T.filter(t=>$('rEq').checked? t.status!=='na' : true);
  const st=t=>t.status==='ok'?'<span class="ok">aplicable</span>':t.status==='warn'?'<span class="warn">con alerta</span>':'<span class="na">no aplicable</span>';
  const p2=`<section class="rp">${head}<h2>Ecuaciones de composición corporal (análisis secundario)</h2>
    <p class="note">Densidad corporal convertida a % de grasa con ${$('oConv').value==='brozek'?'Brozek et al. (1963)':'Siri (1961)'}. Población de referencia del evaluado: ${({deportista:'deportista',general:'población general',infantil:'niño o adolescente'})[R.pop]}. Las ecuaciones son específicas de la población en que se desarrollaron: un resultado «con alerta» se puede usar solo como referencia.</p>
    <table><thead><tr><th>Ecuación</th><th class="n">% grasa</th><th class="n">kg grasa</th><th class="n">MLG kg</th><th>Estado</th><th>Población y alertas</th></tr></thead><tbody>${eqs.map(t=>`<tr><td>${esc(t.name)}</td><td class="n">${fmt(t.pct,1)}</td><td class="n">${fmt(t.fatKg,1)}</td><td class="n">${fmt(t.ffmKg,1)}</td><td>${st(t)}</td><td class="al">${esc(t.popTxt)}${t.alerts.length?' <b class="warn">'+t.alerts.map(esc).join(' ')+'</b>':''}</td></tr>`).join('')}</tbody></table>
    ${S.eq?`<img src="${S.eq}" alt="Porcentaje de grasa por ecuación"><p class="note" style="margin-top:-4px">Punto verde: aplicable; naranja: fuera de la población o del rango de validación. Línea ocre discontinua: % de masa adiposa de Kerr, como referencia.</p>`:''}
    <h2>Otros modelos</h2><table><tbody>
      <tr><td>Masa muscular esquelética · Lee et al. (2000)</td><td class="n">${R.L.ok?fmt(R.L.smm,1)+' kg · '+fmt(R.L.pct,1)+' %':'–'}</td><td class="al">${R.L.ok?'Adultos no obesos de 20 a 81 años.'+(R.L.alerts.length?' <b class="warn">'+R.L.alerts.join(' ')+'</b>':''):missTxt(R.L.missing)}</td></tr>
      <tr><td>4 componentes · De Rose y Guimarães (1980)</td><td class="n">${R.F.ok?fmt(R.F.musc,1)+' kg músculo':'–'}</td><td class="al">${R.F.ok?`Grasa (Faulkner) ${fmt(R.F.grasa,1)} kg · ósea (Rocha) ${fmt(R.F.osea,1)} kg · residual (Würch) ${fmt(R.F.resid,1)} kg; músculo por diferencia.`:missTxt(R.F.missing)}</td></tr></tbody></table>
    ${foot()}</section>`;
  // página 3: somatotipo
  const cl=compList().filter(Boolean), pvS=R.PV&&R.PV.S&&R.PV.S.ok? Object.assign({name:R.PV.label},R.PV.S) : null; const cmpAll=(pvS?[pvS]:[]).concat(cl);
  const p3=`<section class="rp">${head}<h2>Somatotipo antropométrico de Heath-Carter</h2>
    ${SO.ok?`<div class="kpis">${kp('Endomorfia',fmt(SO.endo,1),'adiposidad relativa',C2.adip)}${kp('Mesomorfia',fmt(SO.meso,1),'robustez musculoesquelética',C2.musc)}${kp('Ectomorfia',fmt(SO.ecto,1),'linealidad relativa',C2.c1)}${kp('Clasificación',`<span style="font-size:13px">${SO.cls}</span>`,'X '+fmt(SO.X,2)+' · Y '+fmt(SO.Y,2),C2.accent)}</div>
    <div style="display:flex;justify-content:center"><img src="${S.soma}" alt="Somatocarta" style="width:560px"></div>
    ${cmpAll.length?`<table><thead><tr><th>Comparación</th><th class="n">Endo</th><th class="n">Meso</th><th class="n">Ecto</th><th class="n">X</th><th class="n">Y</th><th class="n">SDD</th><th class="n">SAD</th></tr></thead><tbody>${cmpAll.map(c=>`<tr><td>${esc(c.name)}</td><td class="n">${fmt(c.endo,1)}</td><td class="n">${fmt(c.meso,1)}</td><td class="n">${fmt(c.ecto,1)}</td><td class="n">${fmt(c.X,2)}</td><td class="n">${fmt(c.Y,2)}</td><td class="n">${fmt(A.sdd(SO,c),2)}</td><td class="n">${fmt(A.sad(SO,c),2)}</td></tr>`).join('')}</tbody></table>`:''}
    <ul class="note"><li><b>Endomorfia</b>: adiposidad relativa (pliegues tríceps, subescapular y supraespinal, corregidos por la estatura). <b>Mesomorfia</b>: desarrollo musculoesquelético relativo a la estatura (diámetros de húmero y fémur, perímetros corregidos de brazo y pantorrilla). <b>Ectomorfia</b>: linealidad (estatura / ∛masa).</li>
    <li>Somatocarta: X = ecto − endo; Y = 2·meso − (endo + ecto). SDD = √(3·ΔX² + ΔY²); SAD = √(Δendo² + Δmeso² + Δecto²). Un SDD ≥ 2 o un SAD ≥ 1 se suelen considerar diferencias relevantes.</li></ul>`:`<p class="note">${SO.missing?missTxt(SO.missing):''}</p>`}
    ${foot()}</section>`;
  // página 4: Phantom
  const p4=`<section class="rp">${head}<h2>Perfil de proporcionalidad Phantom</h2>
    <p class="note">Cada variable se escala a la estatura del Phantom (170,18 cm) y se expresa como puntaje z: z = (v · (170,18 / estatura)^d − P) / s, con d = 1 para longitudes, perímetros, diámetros y pliegues, y d = 3 para masas. El 0 es el Phantom y la franja gris es ±1.${R.PV?' En gris discontinuo: '+esc(R.PV.label)+'.':''}</p>
    <div class="phg">${S.ph.map(p=>`<figure><h3>${p.t}</h3><img src="${p.img}" alt="${p.t}"></figure>`).join('')}</div>
    ${foot()}</section>`;
  // página 5: medidas y ETM
  const mt=gs=>gs.map(gid=>{ const G=A.GROUPS.find(g=>g.id===gid); const rows=G.vars.filter(v=>(M[v[0]]||[]).some(isF)); if(!rows.length) return ''; return `<tr class="g"><td colspan="6">${G.name}</td></tr>`+rows.map(([k,nm,u])=>{ const m=M[k]||[], r=A.replicate(m,tolOf(k)); return `<tr><td>${nm.replace(' (1 cm del pliegue glúteo)',' (1 cm glúteo)').replace(' mesoesternal','')}</td><td class="n">${m.slice(0,3).map(x=>isF(x)?fmt(x,1):'·').join(' / ')}</td><td class="n"><b>${fmt(r.final,k==='peso'?2:1)}</b></td><td class="n">${u}</td><td class="n">${r.temPct!=null?fmt(r.temPct,2):'–'}</td></tr>`; }).join(''); }).join('');
  const th='<thead><tr><th>Variable</th><th class="n">M1 / M2 / M3</th><th class="n">Final</th><th></th><th class="n">ETM %</th></tr></thead>';
  const es=etmSummary();
  const gsum=A.GROUPS.map(g=>{ const rs=g.vars.map(v=>A.replicate(M[v[0]]||[],tolOf(v[0]))).filter(x=>x.temPct!=null); if(!rs.length) return ''; const tol=A.TOL[$('tol').value][g.tol]; return `<tr><td>${g.name}</td><td class="n">${rs.length}</td><td class="n">${fmt(rs.reduce((s,x)=>s+x.temPct,0)/rs.length,2)} %</td><td class="n">${fmt(Math.max(...rs.map(x=>x.temPct)),2)} %</td><td class="n">≤ ${fmt(tol,1)} %</td></tr>`; }).join('');
  const p5=`<section class="rp">${head}<h2>Medidas (protocolo ISAK) y error técnico de medición</h2>
    <div class="two"><div><table class="mt2">${th}<tbody>${mt(['bas','pl','di'])}</tbody></table></div><div><table class="mt2">${th}<tbody>${mt(['pe','lo'])}</tbody></table></div></div>
    <p class="note">Valor final: media de dos medidas o mediana de tres. ETM % del sitio = DE de las réplicas / media × 100. Tolerancia: ${$('tol').value==='n1'?'nivel 1 ISAK (pliegues 7,5 %, otras 1,5 %)':'niveles 2–4 ISAK (pliegues 5 %, otras 1 %)'}.</p>
    ${gsum?`<h2>ETM de esta evaluación por grupo</h2><table><thead><tr><th>Grupo</th><th class="n">Sitios con réplica</th><th class="n">ETM % medio</th><th class="n">ETM % máximo</th><th class="n">Tolerancia</th></tr></thead><tbody>${gsum}</tbody></table>`:''}
    ${es.length?`<h2>Estudio de fiabilidad del antropometrista</h2><table><thead><tr><th>Grupo</th><th class="n">Variables</th><th class="n">Sujetos</th><th class="n">ETM % medio</th><th class="n">ETM % máximo</th><th class="n">Fuera de tolerancia</th></tr></thead><tbody>${es.map(s=>`<tr><td>${s.name}</td><td class="n">${s.nv}</td><td class="n">${s.n}</td><td class="n">${fmt(s.mu,2)} %</td><td class="n">${fmt(s.mx,2)} %</td><td class="n">${s.out}</td></tr>`).join('')}</tbody></table>`:''}
    ${foot()}</section>`;
  // página 6: comentarios, métodos y referencias
  const notes=$('rNotes').value.replace(/\s+$/,''), box=$('rBox').checked;
  const eqCites=[...new Set(R.T.filter(t=>t.pct!=null&&($('rEq').checked? t.status!=='na' : true)).map(t=>EQREF[t.ref]).filter(Boolean))];
  const p6=`<section class="rp">${head}<h2>Comentarios del evaluador</h2>
    <div class="cmt">${notes?`<div class="txt">${esc(notes)}</div>`:''}${box?'<div class="ln"></div>'.repeat(17):''}</div>
    <h2>Métodos</h2>
    <ul class="note" style="font-size:10.2px;color:#3A4655"><li><b>Medición:</b> protocolo ISAK; ${esc(info.iEquipo||'equipo no especificado')}. Réplicas por sitio; tercera medida cuando la diferencia entre las dos primeras supera la tolerancia.</li>
    <li><b>Composición corporal:</b> fraccionamiento anatómico en 5 componentes (Kerr, 1988) a partir del modelo Phantom; masa ósea de la cabeza calculada aparte y masa residual escalada por la talla sentado.</li>
    <li><b>Somatotipo:</b> método antropométrico de Heath-Carter (Carter y Heath, 1990). <b>Proporcionalidad:</b> estrategia Phantom (Ross y Wilson, 1974).</li></ul>
    <p class="note"><b>Cómo citar esta herramienta:</b> ${esc(HOWTOCITE)}</p>
    <p class="note">Referencias: ${REFS.concat(eqCites).map(esc).join(' · ')}.</p>
    ${foot()}</section>`;
  const PF=SEC.indexOf('perfil')>=0? R.PF : null, mo=PF&&PF.rows.find(r=>(r.id==='mo_moore'||r.id==='mo_mirwald')&&r.valor!=null);
  const gz=PF&&PF.rows.find(r=>r.id==='imc_oms'&&r.valor!=null), gimg=gz? withLight(()=>echSnap(d=>growthE(d,[{edad:PF.edad,imc:PF.bmi,label:fdate($('iFecha').value)}],PF.sexo),700,300)) : '';
  const pPF=PF? `<section class="rp">${head}<h2>Perfil por edad: ${esc(PF.p.nombre)}</h2><p class="note">${esc(PF.p.descripcion)}</p>${gimg?`<h3>IMC para la edad · OMS 2007 (5–19 años)</h3><img src="${gimg}" alt="IMC para la edad" style="width:100%">`:''}${mo?`<h3>Maduración somática · ${esc(mo.nombre)}</h3>`+matBar(mo.valor):''}<table class="pft">${pfTableHTML(PF.rows,'n')}</table><p class="note">Los puntos de corte orientan el tamizaje; no reemplazan la evaluación clínica. Si la edad está fuera del rango de validación de una ecuación, el valor se informa con una alerta.</p>${foot()}</section>` : '';
  const pNG=ngReportPage(head,foot());
  const pages=[p1]; if(pPF) pages.push(pPF); if(pNG) pages.push(pNG); if(SEC.indexOf('ecuaciones')>=0||SEC.indexOf('otros')>=0) pages.push(p2); if(SEC.indexOf('soma')>=0&&SO.ok) pages.push(p3);
  if(SEC.indexOf('phantom')>=0&&R.P.ok) pages.push(p4); if(SEC.indexOf('medidas')>=0) pages.push(p5); pages.push(p6);
  return `<style>${REPORT_CSS}</style>`+pages.map((p,i)=>p.replace('\u0000FOOT\u0000',rFoot(FOOTT,i+1,pages.length))).join('');
}
async function makePDF(){
  const html=buildReport(); if(!html){ toast('Primero ingresa medidas suficientes.'); return; }
  toast('Generando el PDF…');
  try{ await htmlToPdf(html,`informe-cineantropometrico_${slug($('iNombre').value)}_${$('iFecha').value||'sin-fecha'}.pdf`); }
  catch(e){ toast('No se pudo generar el PDF ('+(e&&e.message||e)+'). Usa «Descargar como HTML» y luego imprímelo como PDF.'); }
}
$('rPdf').addEventListener('click',makePDF);
$('rPrev').addEventListener('click',()=>{ const html=buildReport(); const pv=$('rPreview'); if(!html){ toast('Primero ingresa medidas suficientes.'); return; } pv.innerHTML=html; pv.hidden=false; $('rPrev').textContent='Actualizar vista previa'; });
$('rHtml').addEventListener('click',()=>{ const html=buildReport(); if(!html){ toast('Primero ingresa medidas suficientes.'); return; }
  const doc=`<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Informe cineantropométrico</title><style>`+FONTCSS+`</style><style>@page{size:A4;margin:0}body{margin:0;background:#ccc}.rp{margin:0 auto 12px}@media print{body{background:#fff}.rp{margin:0;page-break-after:always}}</style></head><body>${html}</body></html>`;
  saveFile(`informe-cineantropometrico_${slug($('iNombre').value)}.html`,doc); });

// ---------- base de evaluaciones (se guarda en este navegador) ----------
const DBKEY='antro_eval_db_v1', ETMKEY='antro_etm_v1';
let MEMDB=null, CURID=null; const SEL=new Set();
const store={ ok:(()=>{ try{ const k='__t'; localStorage.setItem(k,'1'); localStorage.removeItem(k); return true; }catch(e){ return false; } })() };
function dbAll(){ if(!store.ok) return MEMDB||(MEMDB=[]); try{ return JSON.parse(localStorage.getItem(DBKEY)||'[]'); }catch(e){ return []; } }
function dbSave(list){ if(!store.ok){ MEMDB=list; return true; } try{ localStorage.setItem(DBKEY,JSON.stringify(list)); return true; }catch(e){ dbMsg('No se pudo guardar: el almacenamiento del navegador está lleno o bloqueado. Exporta la base.',true); return false; } }
function saveETM(){ if(store.ok) try{ localStorage.setItem(ETMKEY,JSON.stringify(ETM)); }catch(e){} }
function loadETM(){ if(store.ok) try{ const o=JSON.parse(localStorage.getItem(ETMKEY)||'null'); if(o&&typeof o==='object') ETM=o; }catch(e){} }
const uid=()=>Date.now().toString(36)+Math.random().toString(36).slice(2,7);
const normName=s=>String(s||'').normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase().replace(/\s+/g,' ').trim();
function dbMsg(t,warn){ const m=$('dbMsg'); m.textContent=t; m.classList.toggle('warn',!!warn); }
function recordFromCurrent(id){ return {id:id||uid(),savedAt:new Date().toISOString(),info:getInfo(),M:JSON.parse(JSON.stringify(M)),COMPS:JSON.parse(JSON.stringify(COMPS)),notes:$('rNotes').value,warn:PARSE_WARN.slice()}; }
function recDate(r){ return r.info&&r.info.iFecha? r.info.iFecha : (r.savedAt||'').slice(0,10); }
function saveCurrent(asNew){
  const V=valuesOf(); if(!ALLV.some(k=>V[k]!=null)){ dbMsg('No hay medidas que guardar.',true); return; }
  if(!$('iNombre').value.trim()){ dbMsg('Escribe el nombre o código del evaluado antes de guardar.',true); $('iNombre').focus(); return; }
  const list=dbAll(); let i= !asNew&&CURID? list.findIndex(r=>r.id===CURID) : -1;
  const rec=recordFromCurrent(i>=0? CURID : null); if(i>=0) list[i]=rec; else list.push(rec);
  if(dbSave(list)){ CURID=rec.id; dbMsg(`${i>=0?'Evaluación actualizada':'Evaluación guardada'}: ${rec.info.iNombre} · ${fdate(recDate(rec))}.${store.ok?'':' Este navegador no permite guardar: exporta la base antes de cerrar.'}`, !store.ok); renderDB(); curTag(); }
}
function curTag(){ const r=CURID&&dbAll().find(x=>x.id===CURID); $('curRec').textContent= r? `Evaluación de la base: ${r.info.iNombre} · ${fdate(recDate(r))} (los cambios se guardan con «Guardar en la base»)` : 'Evaluación no guardada en la base.'; }
function loadRecord(r){
  M=JSON.parse(JSON.stringify(r.M||{})); COMPS=JSON.parse(JSON.stringify(r.COMPS||[])); INFO.forEach(id=>$(id).value=''); setInfo(r.info||{}); $('rNotes').value=r.notes||''; PARSE_WARN=r.warn||[];
  if($('iNac').value&&$('iFecha').value) syncAge(); protFromEval(); CURID=r.id; fillMeasureInputs(); renderComps(); compute(); curTag();
  setMsg(`Evaluación cargada desde la base: ${r.info.iNombre} · ${fdate(recDate(r))}.`); window.scrollTo({top:0,behavior:'smooth'});
}
// resultados de un registro, recalculados con el motor actual (las correcciones de fórmulas se aplican a lo ya guardado)
function evalRecord(r){
  const V={}; ALLV.forEach(k=>V[k]=A.finalValue((r.M||{})[k]||[]));
  const inf=r.info||{}, sexo=inf.iSexo||null; let edad=num(inf.iEdad); const a=A.ageOf(dateOf(inf.iNac),dateOf(inf.iFecha)); if(a!=null) edad=a;
  const K=A.kerr(V,sexo,edad,{ajustar:$('oAdj').checked}), S=A.somatotype(V), P=A.phantom(V), I=A.indices(V,K,S);
  return {r,V,sexo,edad,K,S,P,I,date:recDate(r),name:inf.iNombre||'—'};
}
function renderDB(){
  const list=dbAll(), q=normName($('dbFilter').value);
  [...SEL].forEach(id=>{ if(!list.some(r=>r.id===id)) SEL.delete(id); });
  const groups={}; list.forEach(r=>{ const k=normName(r.info&&r.info.iNombre)||'(sin nombre)'; (groups[k]=groups[k]||[]).push(r); });
  const keys=Object.keys(groups).filter(k=>!q||k.includes(q)).sort(), CAMP=clasCampos(list);
  $('dbCount').textContent=`${list.length} evaluaciones · ${Object.keys(groups).length} evaluados${store.ok?'':' · sin almacenamiento permanente'}`;
  let h='';
  keys.forEach(k=>{ const rs=groups[k].sort((a,b)=>recDate(a).localeCompare(recDate(b))); const nm=rs[rs.length-1].info.iNombre||'(sin nombre)';
    h+=`<tr class="grp"><td colspan="9"><span style="text-transform:none;letter-spacing:0;font-size:13px;color:var(--ink)">${esc(nm)}</span> · ${rs.length} ${rs.length>1?'evaluaciones':'evaluación'} ${rs.length>1?`<button class="btn sm" data-all="${esc(k)}" style="margin-left:8px">Comparar todas</button>`:''}</td></tr>`;
    rs.forEach(r=>{ const e=evalRecord(r), s6=e.I.find(x=>x.k==='s6');
      h+=`<tr${r.id===CURID?' style="font-weight:600"':''}><td><input type="checkbox" data-sel="${r.id}" ${SEL.has(r.id)?'checked':''} aria-label="Seleccionar para comparar"></td><td class="num">${fdate(recDate(r))}</td><td>${esc(clasResumen(r.info,CAMP))}</td><td class="num">${fmt(e.V.peso,1)}</td><td class="num">${s6?fmt(s6.v,1):'–'}</td><td class="num">${e.K.ok?fmt(e.K.by.adip.pctPeso,1):'–'}</td><td class="num">${e.K.ok?fmt(e.K.by.musc.kg,1):'–'}</td><td class="num">${e.S.ok?fmt(e.S.endo,1)+'–'+fmt(e.S.meso,1)+'–'+fmt(e.S.ecto,1):'–'}</td><td><button class="btn sm" data-load="${r.id}">Cargar</button> <button class="btn sm" data-del="${r.id}">Eliminar</button></td></tr>`; }); });
  $('dbTable').tBodies[0].innerHTML= h||`<tr><td colspan="9" class="note">${list.length?'Ningún evaluado coincide con la búsqueda.':'La base está vacía. Guarda la evaluación actual o importa tus PFK.'}</td></tr>`;
  $('cmpCount').textContent= SEL.size? `${SEL.size} seleccionada${SEL.size>1?'s':''}` : 'Ninguna seleccionada';
  renderCompare(); renderClasForm(); renderClasAdmin(); renderNorm();
}
$('dbTable').addEventListener('change',e=>{ const id=e.target.dataset.sel; if(!id) return; if(e.target.checked){ if(SEL.size>=6){ e.target.checked=false; dbMsg('Se comparan hasta 6 evaluaciones.',true); return; } SEL.add(id); } else SEL.delete(id); renderDB(); });
$('dbTable').addEventListener('click',e=>{
  const b=e.target.closest('button'); if(!b) return;
  if(b.dataset.load){ const r=dbAll().find(x=>x.id===b.dataset.load); if(r) loadRecord(r); }
  else if(b.dataset.del){ if(b.dataset.armed!=='1'){ b.dataset.armed='1'; b.textContent='¿Eliminar? Confirma'; b.classList.add('primary'); setTimeout(()=>{ if(b.isConnected){ b.dataset.armed=''; b.textContent='Eliminar'; b.classList.remove('primary'); } },4000); return; }
    const list=dbAll().filter(x=>x.id!==b.dataset.del); SEL.delete(b.dataset.del); if(CURID===b.dataset.del){ CURID=null; curTag(); } dbSave(list); dbMsg('Evaluación eliminada.'); renderDB(); }
  else if(b.dataset.all){ SEL.clear(); dbAll().filter(r=>normName(r.info&&r.info.iNombre)===b.dataset.all).sort((a,c)=>recDate(a).localeCompare(recDate(c))).slice(-6).forEach(r=>SEL.add(r.id)); renderDB(); $('cmpBox').scrollIntoView({behavior:'smooth'}); }
});
$('dbFilter').addEventListener('input',renderDB);
$('dbSave').addEventListener('click',()=>saveCurrent(false)); $('dbSaveNew').addEventListener('click',()=>saveCurrent(true));
$('dbSave2').addEventListener('click',()=>saveCurrent(false));
$('cmpClear').addEventListener('click',()=>{ SEL.clear(); renderDB(); });
$('dbExport').addEventListener('click',()=>{ const list=dbAll(); if(!list.length){ dbMsg('La base está vacía.',true); return; } saveFile(`base-cineantropometria_${new Date().toISOString().slice(0,10)}.json`,new Blob([JSON.stringify({app:'calculadora-cineantropometrica',kind:'base',version:1,exported:new Date().toISOString(),records:list,ETM,BRAND,evaluadores:EVS,clasCampos:clasLoad(),grupos:ngLoad()},null,1)],{type:'application/json'})); });
$('dbImport').addEventListener('change',async e=>{ const files=[...e.target.files]; e.target.value=''; if(!files.length) return;
  const list=dbAll(); let add=0, upd=0, skip=0, bad=[];
  const same=(a,b)=>normName(a.info.iNombre)===normName(b.info.iNombre)&&recDate(a)===recDate(b)&&A.finalValue((a.M||{}).peso||[])===A.finalValue((b.M||{}).peso||[]);
  for(const f of files){
    try{ const {kind,o}=await readAny(f); let recs=[];
      if(kind==='json'&&o.kind==='base'){ recs=o.records||[]; if(Array.isArray(o.clasCampos)){ CLAS=clasUnion(clasLoad(),o.clasCampos); clasSave(); } if(Array.isArray(o.grupos)){ const gi=new Set(ngLoad().map(g=>g.id)); NG=ngLoad().concat(o.grupos.filter(g=>g&&g.id&&!gi.has(g.id))); ngSave(); } if(o.BRAND&&!BRAND.logo&&!BRAND.bLab&&!BRAND.bInst){ BRAND=Object.assign({logo:''},o.BRAND); saveBrand(); applyBrandUI(); } if(o.ETM&&!Object.keys(ETM).length){ ETM=o.ETM; saveETM(); renderETM(); }
        if(Array.isArray(o.evaluadores)){ o.evaluadores.forEach(ev=>{ if(!ev||!ev.id) return; const cur=evById(ev.id)||evByName(ev.nombre); if(!cur){ EVS.push(ev); return; }
          (ev.estudios||[]).forEach(s=>{ if(!(cur.estudios||[]).some(x=>x.id===s.id)) (cur.estudios=cur.estudios||[]).push(s); }); if(!cur.activo) cur.activo=ev.activo; }); saveEvs(); renderEvs(); } }
      else if(kind==='json') recs=[{id:o.id||uid(),savedAt:new Date().toISOString(),info:o.info||{},M:o.M||{},COMPS:o.COMPS||[],notes:o.notes||''}];
      else recs=[{id:uid(),savedAt:new Date().toISOString(),info:o.info,M:o.M,COMPS:[],notes:'',src:f.name,warn:o.warn||[]}];
      recs.forEach(r=>{ if(!r.info||!r.M) return; if(!r.info.iNombre) r.info.iNombre=f.name.replace(/\.[^.]+$/,'');
        const j=list.findIndex(x=>x.id===r.id); if(j>=0){ list[j]=r; upd++; return; }
        if(list.some(x=>same(x,r))){ skip++; return; } list.push(r); add++; });
    }catch(err){ bad.push(f.name); } }
  dbSave(list); renderDB();
  dbMsg(`Importación: ${add} nuevas, ${upd} actualizadas, ${skip} repetidas omitidas.${bad.length?' No se pudieron leer: '+bad.join(', ')+'.':''}`, !!bad.length); });

// ---------- clasificación del sujeto (texto libre; la disciplina va en iAct, el resto en info.clas) ----------
const CLASKEY='antro_clas_campos_v1', CLAS_BASE=['Posición o modalidad','Nivel competitivo','Categoría'], DISC='Disciplina o actividad';
let CLAS=null, CLAS_VALS={}, CLAS_SHOWN='';
function clasLoad(){ if(CLAS) return CLAS; CLAS=CLAS_BASE.slice(); if(store.ok) try{ const o=JSON.parse(localStorage.getItem(CLASKEY)||'null'); if(Array.isArray(o)) CLAS=o.map(A.clasClean).filter(Boolean); }catch(e){} return CLAS; }
function clasSave(){ if(store.ok) try{ localStorage.setItem(CLASKEY,JSON.stringify(CLAS)); }catch(e){} }
function clasUnion(a,b){ const out=[],seen=new Set(); [...a,...b].forEach(c=>{ const k=A.clasNorm(c); if(k&&!seen.has(k)){ seen.add(k); out.push(c); } }); return out; }
function clasCampos(list,extra){ list=list||dbAll(); const used=[]; list.forEach(r=>Object.entries((r.info&&r.info.clas)||{}).forEach(([k,v])=>{ if(A.clasClean(v)) used.push(k); }));
  if(extra) Object.entries(extra).forEach(([k,v])=>{ if(A.clasClean(v)) used.push(k); }); return clasUnion(clasLoad(),used); }
function clasFind(obj,campo){ const n=A.clasNorm(campo), e=Object.entries(obj||{}).find(([k])=>A.clasNorm(k)===n); return e? A.clasClean(e[1]) : ''; }
function clasGet(info,campo){ return campo===DISC? A.clasClean(info.iAct) : clasFind(info.clas,campo); }
function clasPut(info,campo,v){ v=A.clasClean(v); if(campo===DISC){ info.iAct=v; return; } const n=A.clasNorm(campo), c={};
  Object.entries(info.clas||{}).forEach(([k,x])=>{ if(A.clasNorm(k)!==n) c[k]=x; }); if(v) c[campo]=v; info.clas=c; }
function clasValoresDe(list,campo){ return A.clasValores(list.map(r=>({sujeto:r.info&&r.info.iNombre,id:r.id,valor:clasGet(r.info||{},campo)}))); }
function clasResumen(info,campos){ return [DISC,...(campos||clasCampos())].map(c=>clasGet(info||{},c)).filter(Boolean).join(' · '); }
function clasInputs(){ const o={}; document.querySelectorAll('#clasForm [data-clas]').forEach(i=>{ const v=A.clasClean(i.value); if(v) o[i.dataset.clas]=v; }); return o; }
const optsOf=vals=>vals.map(v=>`<option value="${esc(v.etiqueta)}">`).join('');
// datalists del autocompletado y, si cambió la lista de campos, los campos del formulario (conserva lo escrito)
function renderClasForm(cur){
  const list=dbAll(), keep=cur||clasInputs(), campos=clasCampos(list,keep);
  CLAS_VALS={}; [DISC,...campos].forEach(c=>CLAS_VALS[c]=clasValoresDe(list,c));
  $('dl_act').innerHTML=optsOf(CLAS_VALS[DISC]);
  $('clasLists').innerHTML=campos.map((c,i)=>`<datalist id="dl_c${i}">${optsOf(CLAS_VALS[c])}</datalist>`).join('');
  const sig=JSON.stringify(campos);
  if(cur||sig!==CLAS_SHOWN){ CLAS_SHOWN=sig;
    $('clasForm').innerHTML=campos.map((c,i)=>`<label>${esc(c)}<input type="text" data-clas="${esc(c)}" list="dl_c${i}" autocomplete="off" value="${esc(clasFind(keep,c))}"></label>`).join(''); }
}
// si el valor ya existe con otra escritura, se usa la registrada
function clasCanon(inp,campo){ const v=A.clasClean(inp.value); if(!v) return; const hit=(CLAS_VALS[campo]||[]).find(x=>x.clave===A.clasNorm(v)); if(hit&&hit.etiqueta!==inp.value){ inp.value=hit.etiqueta; schedule(); } }
$('clasForm').addEventListener('input',schedule);
$('clasForm').addEventListener('change',e=>{ const c=e.target.dataset&&e.target.dataset.clas; if(c) clasCanon(e.target,c); });
$('iAct').addEventListener('change',e=>clasCanon(e.target,DISC));

// pantalla para ordenar las etiquetas
function caMsg(t,warn){ const m=$('caMsg'); m.textContent=t; m.classList.toggle('warn',!!warn); }
function renderClasAdmin(){
  const list=dbAll(), campos=[DISC,...clasCampos(list)], sel=$('caCampo'), prev=sel.value;
  sel.innerHTML=campos.map(c=>`<option>${esc(c)}</option>`).join(''); sel.value=campos.includes(prev)? prev : DISC;
  const c=sel.value, vals=clasValoresDe(list,c), sin=list.filter(r=>!clasGet(r.info||{},c)).length;
  $('caTable').tBodies[0].innerHTML= vals.map(v=>`<tr><td><input type="checkbox" data-ca="${esc(v.clave)}" aria-label="Marcar ${esc(v.etiqueta)}"></td><td>${esc(v.etiqueta)}</td><td class="num">${v.sujetos}</td><td class="num">${v.evaluaciones}</td><td class="note">${v.variantes.length>1?esc(v.variantes.join(' | ')):''}</td></tr>`).join('')
    || `<tr><td colspan="5" class="note">Ninguna evaluación guardada tiene un valor en este campo.</td></tr>`;
  $('caSin').textContent=`${sin} de ${list.length} evaluaciones sin valor en «${c}».`;
  $('caDl').innerHTML=optsOf(vals);
  ['caDel','caRen','caRenBtn'].forEach(id=>$(id).disabled= c===DISC);
}
function caInput(campo){ return campo===DISC? $('iAct') : [...document.querySelectorAll('#clasForm [data-clas]')].find(i=>A.clasNorm(i.dataset.clas)===A.clasNorm(campo)); }
function caRename(hacia){
  const c=$('caCampo').value, keys=new Set([...document.querySelectorAll('#caTable [data-ca]:checked')].map(x=>x.dataset.ca));
  if(!keys.size){ caMsg('Marca uno o más valores de la tabla.',true); return false; }
  hacia=A.clasClean(hacia);
  const list=dbAll(); let n=0;
  list.forEach(r=>{ const v=clasGet(r.info||{},c); if(v&&keys.has(A.clasNorm(v))&&v!==hacia){ r.info=r.info||{}; clasPut(r.info,c,hacia); n++; } });
  const inp=caInput(c); if(inp&&keys.has(A.clasNorm(inp.value))){ inp.value=hacia; schedule(); }
  if(dbSave(list)){ caMsg(n===1?'1 evaluación actualizada.':`${n} evaluaciones actualizadas.`); $('caHacia').value=''; renderDB(); }
  return true;
}
$('caCampo').addEventListener('change',()=>{ caMsg(''); renderClasAdmin(); });
$('caApply').addEventListener('click',()=>{ if(!A.clasClean($('caHacia').value)){ caMsg('Escribe o elige el nuevo valor.',true); $('caHacia').focus(); return; } caRename($('caHacia').value); });
const arm=(b,txt,fn)=>{ if(b.dataset.armed!=='1'){ const t0=b.textContent; b.dataset.armed='1'; b.textContent=txt; b.classList.add('primary'); setTimeout(()=>{ if(b.isConnected&&b.dataset.armed==='1'){ b.dataset.armed=''; b.textContent=t0; b.classList.remove('primary'); } },4000); return; }
  b.dataset.armed=''; b.classList.remove('primary'); fn(); };
$('caBorrar').addEventListener('click',e=>{ const b=e.currentTarget, t0='Dejar vacíos'; arm(b,'¿Borrar esos valores? Confirma',()=>{ b.textContent=t0; caRename(''); }); });
$('caAdd').addEventListener('click',()=>{ const v=A.clasClean($('caNuevo').value); if(!v){ caMsg('Escribe el nombre del campo nuevo.',true); return; }
  if([DISC,...clasCampos()].some(c=>A.clasNorm(c)===A.clasNorm(v))){ caMsg('Ese campo ya existe.',true); return; }
  CLAS=[...clasLoad(),v]; clasSave(); $('caNuevo').value=''; renderClasForm(clasInputs()); renderClasAdmin(); $('caCampo').value=v; renderClasAdmin(); caMsg(`Campo «${v}» agregado.`); });
function caFieldRename(viejo,nuevo){
  const n=A.clasNorm(viejo), list=dbAll(); let k=0;
  list.forEach(r=>{ const cl=(r.info||{}).clas||{}; const hit=Object.keys(cl).filter(x=>A.clasNorm(x)===n); if(!hit.length) return;
    const v=cl[hit[0]]; hit.forEach(x=>delete cl[x]); if(nuevo&&A.clasClean(v)) clasPut(r.info,nuevo,v); k++; });
  CLAS=clasUnion(clasLoad().map(c=>A.clasNorm(c)===n? nuevo : c).filter(Boolean), nuevo?[nuevo]:[]);
  const cur=clasInputs(), val=clasFind(cur,viejo); Object.keys(cur).forEach(x=>{ if(A.clasNorm(x)===n) delete cur[x]; }); if(nuevo&&val) cur[nuevo]=val;
  clasSave(); if(dbSave(list)){ renderClasForm(cur); renderDB(); if(nuevo) $('caCampo').value=nuevo; renderClasAdmin(); schedule(); }
  return k;
}
$('caRenBtn').addEventListener('click',()=>{ const v=A.clasClean($('caRen').value), c=$('caCampo').value; if(!v){ caMsg('Escribe el nuevo nombre del campo.',true); return; }
  if(A.clasNorm(v)!==A.clasNorm(c)&&[DISC,...clasCampos()].some(x=>A.clasNorm(x)===A.clasNorm(v))){ caMsg('Ya existe un campo con ese nombre.',true); return; }
  const k=caFieldRename(c,v); $('caRen').value=''; caMsg(`Campo renombrado (${k} evaluaciones).`); });
$('caDel').addEventListener('click',e=>{ const c=$('caCampo').value; arm(e.currentTarget,'¿Quitar el campo y sus valores? Confirma',()=>{ e.currentTarget.textContent='Quitar campo'; const k=caFieldRename(c,''); caMsg(`Campo «${c}» quitado${k?` y su valor borrado en ${k} evaluaciones`:''}.`); }); });

// ---------- grupos de referencia (normas; igual que pfk/normas.py) ----------
const NGKEY='antro_grupos_v1', NG_MARK='ANTHROPOS-NORMAS v1';
const NORM_VARS=[...Object.values(A.VAR).map(v=>[v.key,v.name,v.unit,1]),
  ...A.METRICS.filter(m=>!A.VAR[m.key]).map(m=>[m.key,m.label+(m.key==='adip_pct'||m.key==='musc_pct'?' (%)':''),m.unit,m.dec])];
const NV=Object.fromEntries(NORM_VARS.map(([k,n,u,d])=>[k,{n,u,d}]));
const NG_ORIGEN={propia:'propia (tu base)',literatura:'literatura',importada:'importada (agregados)'};
const NG_ESTADO={ok:'✔ n ≥ 20',preliminar:'⚠ referencia preliminar (n < 20)',insuficiente:'✖ n < 10: sin percentiles'};
let NG=null;
function ngLoad(){ if(NG) return NG; NG=[]; if(store.ok) try{ const o=JSON.parse(localStorage.getItem(NGKEY)||'[]'); if(Array.isArray(o)) NG=o.filter(g=>g&&g.id); }catch(e){} return NG; }
function ngSave(){ if(store.ok) try{ localStorage.setItem(NGKEY,JSON.stringify(NG)); }catch(e){ ngMsg('No se pudo guardar el grupo: el almacenamiento del navegador está lleno.',true); } }
function ngMsg(t,warn){ const m=$('ngMsg'); m.textContent=t; m.classList.toggle('warn',!!warn); }
function ngNew(nombre,origen,kw){ const now=new Date().toISOString().slice(0,19); const g=Object.assign({id:uid(),nombre,origen:origen||'propia',creado:now,actualizado:now},kw||{});
  if(g.origen==='propia'&&!g.filtro) g.filtro={sexo:'',edad_min:null,edad_max:null,campos:{},sujeto:'ultima'}; return g; }
function ngItems(list,campos){ return list.map(r=>{ const inf=r.info||{}; let edad=num(inf.iEdad); const a=A.ageOf(dateOf(inf.iNac),dateOf(inf.iFecha)); if(a!=null) edad=a;
  return {id:r.id,sujeto:inf.iNombre||'',fecha:recDate(r)||'',sexo:inf.iSexo||'',edad,campos:Object.fromEntries([DISC,...campos].map(c=>[c,clasGet(inf,c)])),r}; }); }
function ngValues(r){ const e=evalRecord(r); let o={}; try{ o=A.outcomes(e.V,e.sexo||null,e.edad,$('oAdj').checked); }catch(err){}
  const out={}; NORM_VARS.forEach(([k])=>{ out[k]= A.VAR[k]? (e.V[k]!=null&&isFinite(e.V[k])?e.V[k]:null) : (o[k]!=null&&isFinite(o[k])?o[k]:null); }); return out; }
function ngDescribe(recs){ const vals=recs.map(ngValues), out={}; NORM_VARS.forEach(([k])=>{ const s=A.normStats(vals.map(v=>v[k])); if(s) out[k]=s; }); return out; }
function ngSelected(g,list,campos){ return A.normSelect(ngItems(list,campos),g.filtro||{}).map(it=>it.r); }
function ngStats(g,list,campos){ if(g.origen!=='propia'){ const st=g.stats||{}; return {st,n:Math.max(0,...Object.values(st).map(s=>s.n||0)),recs:null}; }
  const recs=ngSelected(g,list,campos); return {st:ngDescribe(recs),n:recs.length,recs}; }
function ngResumen(f){ const p=[]; if(f.sexo) p.push(f.sexo==='F'?'mujeres':'hombres');
  const lo=f.edad_min, hi=f.edad_max; if(lo!=null&&hi!=null) p.push(`${lo}–${hi} años`); else if(lo!=null) p.push(`${lo} años o más`); else if(hi!=null) p.push(`hasta ${hi} años`);
  Object.entries(f.campos||{}).forEach(([c,v])=>{ if(v&&v.length) p.push(`${c}: `+v.map(x=>x||'(sin valor)').join(' o ')); });
  p.push((f.sujeto||'ultima')==='ultima'?'evaluación más reciente':'primera evaluación'); return p.join(' · '); }
const ngNum=v=>{ if(v==null||String(v).trim()==='') return null; const x=Number(String(v).replace(',','.')); if(!isFinite(x)) throw new Error(`valor no numérico: «${v}»`); return x; };

function renderNorm(){
  const groups=ngLoad(), list=dbAll(), campos=clasCampos(list), sel=$('ngSel'), prev=sel.value;
  sel.innerHTML= groups.length? groups.map(g=>`<option value="${g.id}">${esc((g.nombre||'(sin nombre)')+' · '+(NG_ORIGEN[g.origen]||''))}</option>`).join('') : '<option value="">(no hay grupos)</option>';
  if(groups.some(g=>g.id===prev)) sel.value=prev;
  const g=groups.find(x=>x.id===sel.value); $('ngDel').disabled=!g; $('ngCsv').disabled=!g;
  if(!g){ $('ngEdit').innerHTML=''; $('ngInfo').textContent='Crea un grupo con tu base o carga normas de la literatura.'; $('ngTable').innerHTML=''; $('ngSubs').hidden=true; $('ngFoot').hidden=true; return; }
  renderNgCmp();
  if(g.origen==='propia') renderNgEditor(g,list,campos);
  else { const sx={F:'mujeres',M:'hombres'}[g.sexo||'']||'ambos sexos', ed=(g.edad_min!=null||g.edad_max!=null)?` · ${g.edad_min!=null?g.edad_min:''}–${g.edad_max!=null?g.edad_max:''} años`:'';
    $('ngEdit').innerHTML=`<div class="note"><b>${esc(g.nombre)}</b> · ${NG_ORIGEN[g.origen]} · ${sx}${ed}${g.descripcion?'<br>'+esc(g.descripcion):''}${g.cita?'<br>Fuente: '+esc(g.cita):''}${g.congelado?`<br>Estadísticos congelados el ${esc(g.congelado)} (no se recalculan).`:''}</div>`; }
  renderNgStats(g,list,campos);
}
function renderNgEditor(g,list,campos){
  const f=g.filtro, opt=(v,cur)=>`<option value="${v}"${cur===v?' selected':''}>`;
  const fs=[DISC,...campos].map(c=>{ const vals=['',...clasValoresDe(list,c).map(v=>v.etiqueta)], cur=(f.campos||{})[c]||[];
    cur.forEach(v=>{ if(!vals.includes(v)) vals.push(v); });
    return `<fieldset class="ngf"><legend>${esc(c)}</legend>${vals.map(v=>`<label><input type="checkbox" data-ngc="${esc(c)}" value="${esc(v)}"${cur.includes(v)?' checked':''}>${v?esc(v):'<i>(sin valor)</i>'}</label>`).join('')}</fieldset>`; }).join('');
  $('ngEdit').innerHTML=`<div class="form">
    <label>Nombre del grupo<input id="ngNombre" type="text" value="${esc(g.nombre||'')}" placeholder="p. ej., BJJ · hombres adultos · nacional"></label>
    <label>Sexo<select id="ngSexo">${opt('',f.sexo||'')}Ambos</option>${opt('F',f.sexo)}Mujeres</option>${opt('M',f.sexo)}Hombres</option></select></label>
    <label>Edad mínima (años cumplidos)<input id="ngLo" type="number" min="0" max="110" step="1" value="${f.edad_min!=null?f.edad_min:''}"></label>
    <label>Edad máxima (años cumplidos)<input id="ngHi" type="number" min="0" max="110" step="1" value="${f.edad_max!=null?f.edad_max:''}"></label>
    <label>Dato de cada sujeto<select id="ngSuj">${opt('ultima',f.sujeto||'ultima')}Evaluación más reciente</option>${opt('primera',f.sujeto)}Primera evaluación</option></select></label></div>
    <p class="note">Clasificación: marca uno o más valores por campo (nada marcado = cualquiera). «(sin valor)» incluye a quienes no tienen nada en ese campo; en la disciplina equivale a población general.</p>
    <div class="ngfs">${fs}</div>`;
}
function ngReadEditor(g){
  const f=g.filtro, n=id=>{ const v=$(id).value; return v===''?null:Math.max(0,Math.round(Number(v))); };
  g.nombre=A.clasClean($('ngNombre').value)||'Nuevo grupo'; f.sexo=$('ngSexo').value; f.edad_min=n('ngLo'); f.edad_max=n('ngHi'); f.sujeto=$('ngSuj').value;
  const c={}; document.querySelectorAll('#ngEdit [data-ngc]:checked').forEach(i=>{ (c[i.dataset.ngc]=c[i.dataset.ngc]||[]).push(i.value); }); f.campos=c;
  g.actualizado=new Date().toISOString().slice(0,19);
}
function renderNgStats(g,list,campos){
  const {st,n,recs}=ngStats(g,list,campos);
  $('ngInfo').innerHTML= g.origen==='propia'? `<b>${n} sujetos</b> · ${NG_ESTADO[A.normEstado(n)]} · <span class="note">${esc(ngResumen(g.filtro))}</span>` : `<b>n máx. ${n||'—'}</b>`;
  $('ngSubs').hidden=!(recs&&recs.length);
  if(recs) $('ngSubsT').tBodies[0].innerHTML=ngItems(recs,campos).map(it=>`<tr><td>${esc(it.sujeto)}</td><td class="num">${fdate(it.fecha)}</td><td>${esc(it.sexo)}</td><td class="num">${it.edad!=null?fmt(it.edad,1):'–'}</td><td>${esc(clasResumen(it.r.info,campos))}</td></tr>`).join('');
  const keys=NORM_VARS.filter(([k])=>st[k]);
  if(!keys.length){ $('ngTable').innerHTML=`<tr><td class="note">${g.origen==='propia'?'Ningún sujeto cumple el filtro todavía.':'El grupo no tiene estadísticos.'}</td></tr>`; $('ngFoot').hidden=true; return; }
  const has=c=>keys.some(([k])=>{ const s=st[k]; return c.startsWith('P')? (s.p||{})[c.slice(1)]!=null : s[c]!=null; });
  const cols=['n','media','de','min','max',...A.NORM_PCTS.map(p=>'P'+p),'asim'].filter(has);
  const lab={n:'n',media:'Media',de:'DE',min:'Mín',max:'Máx',asim:'Asimetría'};
  const val=(s,c)=> c.startsWith('P')? (s.p||{})[c.slice(1)] : s[c];
  $('ngTable').innerHTML=`<thead><tr><th>Variable</th><th>Unidad</th>${cols.map(c=>`<th class="num">${lab[c]||c}</th>`).join('')}</tr></thead><tbody>`+
    keys.map(([k,nm,u,d])=>`<tr><td>${esc(nm)}</td><td>${esc(u)}</td>${cols.map(c=>{ const v=val(st[k],c); return `<td class="num">${v==null?'–':c==='n'?v:fmt(v,d+(c==='de'||c==='asim'?1:0))}</td>`; }).join('')}</tr>`).join('')+'</tbody>';
  $('ngFoot').hidden=false;
}
$('ngSel').addEventListener('change',()=>{ ngMsg(''); renderNorm(); });
$('ngNew').addEventListener('click',()=>{ const g=ngNew('Nuevo grupo'); ngLoad().push(g); ngSave(); renderNorm(); $('ngSel').value=g.id; renderNorm(); $('ngNombre')&&$('ngNombre').select(); });
$('ngEdit').addEventListener('change',()=>{ const g=ngLoad().find(x=>x.id===$('ngSel').value); if(!g||g.origen!=='propia') return; ngReadEditor(g); ngSave();
  const o=$('ngSel').selectedOptions[0]; if(o) o.textContent=g.nombre+' · '+NG_ORIGEN[g.origen]; const list=dbAll(); renderNgStats(g,list,clasCampos(list)); renderNgCmp(); });
$('ngDel').addEventListener('click',e=>{ const g=ngLoad().find(x=>x.id===$('ngSel').value); if(!g) return;
  arm(e.currentTarget,'¿Eliminar el grupo? Confirma',()=>{ e.currentTarget.textContent='Eliminar grupo'; NG=ngLoad().filter(x=>x.id!==g.id); ngSave(); ngMsg(`Grupo «${g.nombre}» eliminado.`); renderNorm(); }); });
$('ngCsv').addEventListener('click',()=>{ const g=ngLoad().find(x=>x.id===$('ngSel').value); if(!g) return; const list=dbAll(), {st}=ngStats(g,list,clasCampos(list));
  const head=['Código','Variable','Unidad','n','Media','DE','Mín','Máx',...A.NORM_PCTS.map(p=>'P'+p),'Asimetría'];
  const c=v=>v==null?'':String(v).replace('.',','), q=t=>`"${String(t).replace(/"/g,'""')}"`;
  const rows=NORM_VARS.filter(([k])=>st[k]).map(([k,nm,u])=>{ const s=st[k]; return [k,q(nm),q(u),s.n,c(s.media),c(s.de),c(s.min),c(s.max),...A.NORM_PCTS.map(p=>c((s.p||{})[p])),c(s.asim)].join(';'); });
  saveFile(`normas_${slug(g.nombre)}.csv`,new Blob(['﻿'+[head.join(';'),...rows].join('\n')],{type:'text/csv'})); });
// planilla de la literatura (misma que la versión de escritorio)
const NG_INFO=[['Nombre del grupo','nombre'],['Cita o fuente','cita'],['Sexo (F, M o vacío = ambos)','sexo'],['Edad mínima (años)','edad_min'],['Edad máxima (años)','edad_max'],['Descripción (disciplina, nivel, posición…)','descripcion']];
const NG_HEAD=['Código','Variable','Unidad','n','Media','DE',...A.NORM_PCTS.map(p=>'P'+p)];
$('ngTpl').addEventListener('click',()=>{
  const aoa=[[NG_MARK,'No cambies esta celda ni la columna «Código».'],...NG_INFO.map(([l])=>[l,'']),[],NG_HEAD,...NORM_VARS.map(([k,n,u])=>[k,n,u])];
  const ws=XLSX.utils.aoa_to_sheet(aoa); ws['!cols']=[42,34,9,7,9,9,8,8,8,8,8,8,8].map(w=>({wch:w}));
  const info=XLSX.utils.aoa_to_sheet([['Planilla de normas de la literatura · Anthropos'],[''],['1. Completa los datos del grupo (filas 2 a 7): nombre, cita completa, sexo, rango de edad y descripción.'],['2. Para cada variable que informe el estudio escribe n, media y DE. Los percentiles son opcionales.'],['3. Deja vacías las variables que el estudio no informa (no pongas 0).'],['4. Usa las mismas unidades de la columna «Unidad» (pliegues en mm, perímetros en cm, masa en kg).'],['5. Revisa dos veces los valores transcritos: Anthropos no puede detectar un error de copia.'],['6. Carga la planilla en «Grupos de referencia» → «Cargar planilla completada».']]);
  info['!cols']=[{wch:110}]; const wb=XLSX.utils.book_new(); XLSX.utils.book_append_sheet(wb,ws,'Normas'); XLSX.utils.book_append_sheet(wb,info,'Instrucciones');
  saveFile('planilla_normas_anthropos.xlsx',new Blob([XLSX.write(wb,{bookType:'xlsx',type:'array'})],{type:'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'})); });
function ngParseRows(rows){
  rows=rows.map(r=>{ r=Array.from(r||[]); while(r.length<13) r.push(null); return r; });
  if(!rows.length||String(rows[0][0]==null?'':rows[0][0]).trim()!==NG_MARK) throw new Error('no es la planilla de normas de Anthropos (falta la marca en A1)');
  const info={}, warn=[], labels=Object.fromEntries(NG_INFO.map(([l,k])=>[A.clasNorm(l),k])); let hi=null;
  for(let i=1;i<rows.length;i++){ const lab=A.clasNorm(rows[i][0]); if(lab===A.clasNorm('Código')){ hi=i; break; } if(labels[lab]) info[labels[lab]]=rows[i][1]; }
  if(hi==null) throw new Error('no se encontró la fila de encabezado «Código»');
  const nombre=A.clasClean(info.nombre); if(!nombre) throw new Error('falta el nombre del grupo');
  const sexo=String(info.sexo==null?'':info.sexo).trim().toUpperCase().slice(0,1); if(!['','F','M'].includes(sexo)) throw new Error('el sexo debe ser F, M o vacío');
  const stt={};
  rows.slice(hi+1).forEach(r=>{ const k=String(r[0]==null?'':r[0]).trim(); if(!k) return; let n,media,de,pc;
    try{ n=ngNum(r[3]); media=ngNum(r[4]); de=ngNum(r[5]); pc={}; A.NORM_PCTS.forEach((p,j)=>{ const v=ngNum(r[6+j]); if(v!=null) pc[String(p)]=v; }); }catch(e){ warn.push(`${k}: ${e.message}; se omite.`); return; }
    if(media==null) return; if(!NV[k]){ warn.push(`Código desconocido «${k}»; se omite.`); return; }
    if(de==null||de<=0){ warn.push(`${NV[k].n}: falta la DE (o no es positiva); se omite.`); return; }
    const vs=A.NORM_PCTS.filter(p=>pc[p]!=null).map(p=>pc[p]); if(vs.some((v,j)=>j&&v<vs[j-1])){ warn.push(`${NV[k].n}: los percentiles no van en orden creciente; se omiten.`); pc={}; }
    if(n==null) warn.push(`${NV[k].n}: sin n informado.`);
    stt[k]={n:n?Math.round(n):null,media,de,min:null,max:null,asim:null,p:pc}; });
  if(!Object.keys(stt).length) throw new Error('ninguna variable tiene media y DE');
  const ed=x=>{ const v=ngNum(x); return v==null?null:Math.trunc(v); };
  const g=ngNew(nombre,'literatura',{cita:A.clasClean(info.cita),descripcion:A.clasClean(info.descripcion),sexo,edad_min:ed(info.edad_min),edad_max:ed(info.edad_max),stats:stt});
  if(!g.cita) warn.push('Sin cita: agrégala para poder informar la fuente de la norma.');
  return {g,warn};
}
$('ngLit').addEventListener('change',async e=>{ const f=e.target.files[0]; e.target.value=''; if(!f) return;
  try{ const wb=XLSX.read(await f.arrayBuffer(),{type:'array'}); const {g,warn}=ngParseRows(XLSX.utils.sheet_to_json(wb.Sheets[wb.SheetNames[0]],{header:1,raw:true,defval:null}));
    ngLoad().push(g); ngSave(); renderNorm(); $('ngSel').value=g.id; renderNorm(); ngMsg(`Grupo «${g.nombre}» importado con ${Object.keys(g.stats).length} variables.${warn.length?' Avisos: '+warn.join(' '):''}`, !!warn.length); }
  catch(err){ ngMsg('No se pudo importar: '+err.message,true); } });
function ngExport(){ const list=dbAll(), campos=clasCampos(list), out=[], omit=[];
  ngLoad().forEach(g=>{ let {st,n}=ngStats(g,list,campos);
    if(g.origen==='propia'){ if(n<A.NORM_MIN_PCT){ omit.push(g.nombre); return; }
      st=Object.fromEntries(Object.entries(st).map(([k,s])=>[k,Object.assign({},s,{min:null,max:null})]));
      const c=Object.assign({},g); delete c.filtro; out.push(Object.assign(c,{origen:'importada',descripcion:ngResumen(g.filtro),congelado:new Date().toISOString().slice(0,10),stats:st})); }
    else out.push(Object.assign({},g,{stats:st})); });
  return {app:'anthropos',kind:'normas',version:1,grupos:out,omitidos:omit}; }
$('ngExp').addEventListener('click',()=>{ const ex=ngExport(); if(!ex.grupos.length){ ngMsg(ex.omitidos.length?`No hay grupos para exportar (con n < 10: ${ex.omitidos.join(', ')}).`:'No hay grupos para exportar.',true); return; }
  saveFile(`normas_anthropos_${new Date().toISOString().slice(0,10)}.json`,new Blob([JSON.stringify(ex,null,1)],{type:'application/json'}));
  ngMsg(`${ex.grupos.length} grupos exportados.${ex.omitidos.length?' No se exportan (n < 10): '+ex.omitidos.join(', ')+'.':''}`); });
$('ngImp').addEventListener('change',async e=>{ const f=e.target.files[0]; e.target.value=''; if(!f) return;
  try{ const o=JSON.parse(await f.text()); if(!o||o.kind!=='normas') throw new Error('el archivo no es un archivo de normas de Anthropos');
    const ids=new Set(ngLoad().map(g=>g.id)), add=(o.grupos||[]).filter(g=>g&&g.id&&g.stats&&g.origen!=='propia'&&!ids.has(g.id));
    NG=ngLoad().concat(add); ngSave(); renderNorm(); ngMsg(`${add.length} grupos importados.`); }
  catch(err){ ngMsg('No se pudo importar: '+err.message,true); } });

// comparación de la evaluación actual con el grupo elegido (igual que normas.compare)
const NG_DEFAULT_VARS=['peso','talla','s6','adip_pct','adip_kg','musc_pct','musc_kg','imo','endo','meso','ecto','imc','cin','bflex'];
let NGCMP=null;
function ngMatches(info,edad,g,campos){ const why=[], sx=info.iSexo||'';
  if(g.origen==='propia'){ const f=g.filtro||{};
    if(f.sexo&&sx!==f.sexo) why.push('sexo distinto');
    const lo=f.edad_min, hi=f.edad_max; if(lo!=null||hi!=null){ const a=edad==null?null:Math.floor(edad+1e-9); if(a==null||(lo!=null&&a<lo)||(hi!=null&&a>hi)) why.push('edad fuera del rango'); }
    Object.entries(f.campos||{}).forEach(([c,vals])=>{ if(vals&&vals.length&&!vals.map(A.clasNorm).includes(A.clasNorm(clasGet(info,c)))) why.push(c.toLowerCase()+' distinta'); }); }
  else { if(g.sexo&&sx&&sx!==g.sexo) why.push('sexo distinto');
    const a=edad==null?null:Math.floor(edad+1e-9); if(a!=null&&((g.edad_min!=null&&a<g.edad_min)||(g.edad_max!=null&&a>g.edad_max))) why.push('edad fuera del rango'); }
  return why; }
function ngCurrent(){ const V=valuesOf(), sexo=$('iSexo').value||null, edad=num($('iEdad').value); let o={}; try{ o=A.outcomes(V,sexo,edad,$('oAdj').checked); }catch(e){}
  const out={}; NORM_VARS.forEach(([k])=>{ const v=A.VAR[k]? V[k] : o[k]; out[k]= v!=null&&isFinite(v)? v : null; }); return {vals:out,edad}; }
function ngValsFrom(V,sexo,edad){ let o={}; try{ o=A.outcomes(V,sexo||null,edad,$('oAdj').checked); }catch(e){}
  const out={}; NORM_VARS.forEach(([k])=>{ const v=A.VAR[k]? V[k] : o[k]; out[k]= v!=null&&isFinite(v)? v : null; }); return out; }
function ngCompare(g,other){
  const list=dbAll(), campos=clasCampos(list), info=getInfo(), me=A.clasNorm(info.iNombre), cur=other? {vals:ngValsFrom(other.V,other.sexo,other.edad),edad:other.edad} : ngCurrent();
  let st, n, raw=null, excl=false;
  if(g.origen==='propia'){ const all=ngSelected(g,list,campos), recs=all.filter(r=>!(me&&A.clasNorm(r.info&&r.info.iNombre)===me)); excl=recs.length<all.length;
    const vals=recs.map(ngValues); st=ngDescribe(recs); n=recs.length; raw={}; NORM_VARS.forEach(([k])=>{ raw[k]=vals.map(v=>v[k]).filter(v=>v!=null); }); }
  else { const x=ngStats(g,list,campos); st=x.st; n=x.n; }
  const keys=(g.vars||NG_DEFAULT_VARS).filter(k=>NV[k]);
  const rows=NORM_VARS.filter(([k])=>keys.includes(k)&&st[k]&&cur.vals[k]!=null).map(([k,nm,u,d])=>Object.assign({key:k,nombre:nm,unidad:u,dec:d},A.normCompareValue(cur.vals[k],st[k],raw&&raw[k])));
  return {grupo:g,n,rows,excluido:excl,no_corresponde:ngMatches(info,cur.edad,g,campos),estado:A.normEstado(n)};
}
function ngCmpRows(c,cls){ return c.rows.map(r=>{ const d=r.dec, ms=r.de? `${fmt(r.media,d)} ± ${fmt(r.de,d+1)}` : fmt(r.media,d);
  const al=r.alertas.filter(a=>a.indexOf('asimétrica')>=0); return `<tr><td>${esc(r.nombre)}</td><td>${esc(r.unidad)}</td><td class="${cls}"><b>${fmt(r.valor,d)}</b></td><td class="${cls}">${ms}</td><td class="${cls}">${r.z!=null?sg(r.z,2):'–'}</td><td class="${cls}">${esc(r.pct_txt||'–')}</td><td>${r.flecha} ${esc(r.lectura)}${al.length?`<br><span class="note" style="color:#b4541f">${esc(al.join('; '))}</span>`:''}</td></tr>`; }).join(''); }
const NG_HEADROW=cls=>`<tr><th>Variable</th><th></th><th class="${cls}">Evaluado</th><th class="${cls}">Grupo (media ± DE)</th><th class="${cls}">z</th><th class="${cls}">Percentil</th><th>Lectura</th></tr>`;
function ngCmpInfo(c){ const g=c.grupo, est={ok:`n = ${c.n}`,preliminar:`n = ${c.n} · referencia preliminar (n < 20)`,insuficiente:`n = ${c.n} · grupo pequeño: sin percentiles (n < 10)`}[c.estado];
  const desc= g.origen==='propia'? 'Base propia · '+ngResumen(g.filtro) : [g.origen==='literatura'?'Literatura':'Importado',g.descripcion,g.cita?'Fuente: '+g.cita:'',g.congelado?'estadísticos del '+g.congelado:''].filter(Boolean).join(' · ');
  return {desc:desc+' · '+est, notes:[c.excluido?'El evaluado pertenece al grupo y se excluyó del cálculo para no compararlo consigo mismo.':'', c.no_corresponde.length?'Atención: el evaluado no corresponde al grupo ('+c.no_corresponde.join(', ')+').':''].filter(Boolean)}; }
function ngMetodos(c){ return [...new Set(c.rows.map(r=>r.metodo).filter(Boolean))].sort().map(m=>A.NORM_METODO[m]).join('; '); }
function renderNgVars(g){ const sel=(g&&g.vars)||NG_DEFAULT_VARS;
  $('ngVars').innerHTML=NORM_VARS.map(([k,nm,u])=>`<label><input type="checkbox" data-ngv="${k}"${sel.includes(k)?' checked':''}>${esc(nm)}${u?` <span class="note">(${esc(u)})</span>`:''}</label>`).join(''); }
function renderNgCmp(){
  const box=$('ngCmpBox'); if(!box) return; const g=ngLoad().find(x=>x.id===$('ngSel').value);
  const V=valuesOf(), any=ALLV.some(k=>V[k]!=null);
  if(!g||!any){ NGCMP=null; $('ngCmpT').innerHTML=''; $('ngCmpInfo').textContent= g? 'Ingresa o carga una evaluación para compararla con este grupo.' : ''; box.hidden=!g; return; }
  box.hidden=false; if($('ngVars').dataset.g!==g.id){ renderNgVars(g); $('ngVars').dataset.g=g.id; }
  const c=ngCompare(g); NGCMP=c; const inf=ngCmpInfo(c);
  $('ngCmpInfo').innerHTML=esc(inf.desc)+inf.notes.map(t=>`<br><b>${esc(t)}</b>`).join('');
  $('ngCmpT').innerHTML= c.rows.length? `<thead>${NG_HEADROW('num')}</thead><tbody>${ngCmpRows(c,'num')}</tbody>` : '<tr><td class="note">No hay variables en común entre la evaluación actual y el grupo.</td></tr>';
  renderNgRadar(g,c);
  $('ngCmpFoot').textContent= c.rows.length? `Percentil: ${ngMetodos(c)}. La lectura sitúa al evaluado respecto del grupo (▼▼ < P5, ▼ P5–P25, ● P25–P75, ▲ P75–P95, ▲▲ > P95); si un valor alto o bajo es favorable depende de la variable y del deporte.` : '';
}
$('ngVars').addEventListener('change',()=>{ const g=ngLoad().find(x=>x.id===$('ngSel').value); if(!g) return;
  g.vars=[...document.querySelectorAll('#ngVars [data-ngv]:checked')].map(i=>i.dataset.ngv); ngSave(); renderNgCmp(); });
// deportograma (radar) con ECharts
function ngRadarCfg(g){ return Object.assign({escala:'z',invertir:[]},g.radar||{}); }
function ngRadarSeries(g,c){ const cfg=ngRadarCfg(g), [pts,omit]=A.radarPoints(c.rows,cfg.escala,cfg.invertir), out=[{label:fdate($('iFecha').value)||'evaluación actual',pts,actual:true}];
  if($('ngPrev').checked&&PREV&&PREV.V){ const pc=ngCompare(g,PREV); out.unshift({label:PREV.label||'evaluación anterior',pts:A.radarPoints(pc.rows,cfg.escala,cfg.invertir)[0],actual:false}); }
  return {series:out,omit,escala:cfg.escala}; }
function deportE(el,data){
  const base=data.series[data.series.length-1].pts; if(base.length<3) return echEmpty(el,'El deportograma necesita al menos 3 variables con valor en esta escala.');
  const ch=ech(el,()=>deportE(el,data)); el.__draw=d=>deportE(d,data);
  const z=data.escala==='z', lo=z?-3:0, hi=z?3:100, band=z?[-1,1]:[25,75], mid=z?0:50, n=base.length;
  const fill=v=>Array(n).fill(v);
  const ser=[{value:fill(band[1]),name:z?'grupo: ±1 DE':'grupo: P25–P75',symbol:'none',lineStyle:{width:0},itemStyle:{color:C.sunk},areaStyle:{color:C.sunk,opacity:1},silent:true,z:1},
    {value:fill(band[0]),name:'_mask',symbol:'none',lineStyle:{width:0},areaStyle:{color:C.surface,opacity:1},silent:true,z:2},
    {value:fill(mid),name:z?'media del grupo':'P50 del grupo',symbol:'none',lineStyle:{color:C.muted,width:1.3,type:'dashed'},itemStyle:{color:C.muted},silent:true,z:3}];
  data.series.forEach(s=>{ const by=Object.fromEntries(s.pts.map(p=>[p.key,p])), col=s.actual?C.c1:C.prev;
    ser.push({value:base.map(p=>by[p.key]?by[p.key].r:'-'),name:s.label,symbol:'circle',symbolSize:s.actual?9:7,z:s.actual?5:4,
      lineStyle:{color:col,width:s.actual?2.6:1.6,type:s.actual?'solid':'dotted'},itemStyle:{color:col,borderColor:C.surface,borderWidth:1.5}}); });
  ch.setOption({animation:!SNAP,
    legend:{bottom:0,data:ser.filter(x=>x.name!=='_mask').map(x=>x.name),textStyle:{color:C.muted,fontFamily:EF.sans,fontSize:12},itemWidth:18,itemHeight:10},
    tooltip:echTip({trigger:'item',formatter:q=>{ if(q.seriesIndex<3) return ''; const s=data.series[q.seriesIndex-3]; if(!s) return ''; return tBox(esc(s.label),s.actual?C.c1:C.prev,base.map(p=>{ const x=s.pts.find(y=>y.key===p.key); return tRow(esc(p.nombre),x?esc(x.texto):'–'); })); }}),
    radar:{center:['50%','47%'],radius:'66%',startAngle:90,splitNumber:z?6:4,shape:'polygon',
      indicator:base.map(p=>({name:p.nombre+(p.invertido?' ⇄':'')+'\n'+p.texto,min:lo,max:hi})),
      axisName:{color:C.ink,fontFamily:EF.sans,fontSize:11.5,lineHeight:15},
      splitLine:{lineStyle:{color:C.line}},splitArea:{show:false},axisLine:{lineStyle:{color:C.line}}},
    series:ser.map((d,i)=>({type:'radar',z:i+1,silent:i<3,data:[d]}))},{notMerge:true});
}
function renderNgRadar(g,c){
  const cfg=ngRadarCfg(g); $('ngEsc').value=cfg.escala;
  if($('ngInv').dataset.g!==g.id||$('ngInv').dataset.v!==JSON.stringify(g.vars||NG_DEFAULT_VARS)){ $('ngInv').dataset.g=g.id; $('ngInv').dataset.v=JSON.stringify(g.vars||NG_DEFAULT_VARS);
    $('ngInv').innerHTML=c.rows.map(r=>`<label><input type="checkbox" data-ngi="${r.key}"${cfg.invertir.includes(r.key)?' checked':''}>${esc(r.nombre)}</label>`).join(''); }
  $('ngPrevL').hidden=!(PREV&&PREV.V);
  const d=ngRadarSeries(g,c), el=$('ngRadar');
  if(!c.rows.length){ el.hidden=true; $('ngRadarFoot').textContent=''; return; } el.hidden=false; deportE(el,d);
  const pts=d.series[d.series.length-1].pts, notes=[];
  if(d.omit.length) notes.push('Sin dato en esta escala: '+d.omit.join(', ')+'.');
  if(pts.some(p=>p.recortado)) notes.push('Puntos en el borde: valor fuera de la escala'+(d.escala==='z'?' (±3).':' del percentil tabulado.'));
  $('ngRadarFoot').textContent=(d.escala==='z'?'Banda gris: ±1 DE del grupo; línea discontinua: media.':'Banda gris: P25–P75 del grupo; línea discontinua: P50.')+' ⇄ = eje invertido (hacia afuera, menor valor). '+notes.join(' ');
}
$('ngEsc').addEventListener('change',()=>{ const g=ngLoad().find(x=>x.id===$('ngSel').value); if(!g) return; g.radar=Object.assign(ngRadarCfg(g),{escala:$('ngEsc').value}); ngSave(); renderNgCmp(); });
$('ngInv').addEventListener('change',()=>{ const g=ngLoad().find(x=>x.id===$('ngSel').value); if(!g) return; g.radar=Object.assign(ngRadarCfg(g),{invertir:[...document.querySelectorAll('#ngInv [data-ngi]:checked')].map(i=>i.dataset.ngi)}); ngSave(); renderNgCmp(); });
$('ngPrev').addEventListener('change',renderNgCmp);
function ngRadarImg(g,c){ const d=ngRadarSeries(g,c); if(d.series[d.series.length-1].pts.length<3) return '';
  const img=withLight(()=>echSnap(el=>deportE(el,d),760,560)); return img? `<h3>Deportograma</h3><img src="${img}" alt="Deportograma" style="width:82%;display:block;margin:0 auto"><p class="note">${esc($('ngRadarFoot').textContent)}</p>` : ''; }
function ngReportPage(head,foot){
  if(!$('ngRep').checked) return null; const g=ngLoad().find(x=>x.id===$('ngSel').value); if(!g) return null;
  const c=ngCompare(g); if(!c.rows.length) return null; const inf=ngCmpInfo(c);
  return `<section class="rp">${head}<h2>Comparación con grupo de referencia: ${esc(g.nombre)}</h2><p class="note">${esc(inf.desc)}</p>${inf.notes.map(t=>`<p class="note"><b>${esc(t)}</b></p>`).join('')}
    <table><thead>${NG_HEADROW('n')}</thead><tbody>${ngCmpRows(c,'n')}</tbody></table>${ngRadarImg(g,c)}
    <p class="note">z = (valor − media del grupo) / DE. Percentil: ${esc(ngMetodos(c))}. La lectura sitúa al evaluado respecto del grupo (▼▼ < P5, ▼ P5–P25, ● P25–P75, ▲ P75–P95, ▲▲ > P95); no es un juicio de valor: que un valor alto o bajo sea favorable depende de la variable y del deporte.</p>${foot}</section>`; }

// ---------- comparación de evaluaciones (utilidades) ----------
const SERCOL=['prev','c1','c3','c4','c2','accent'];
function cmpSeries(){ const list=dbAll(); return [...SEL].map(id=>list.find(r=>r.id===id)).filter(Boolean).sort((a,b)=>recDate(a).localeCompare(recDate(b))||(a.savedAt||'').localeCompare(b.savedAt||'')).map(evalRecord).map((e,i,arr)=>Object.assign(e,{col:C[SERCOL[SERCOL.length-arr.length+i]],label:fdate(e.date)+(new Set(arr.map(x=>normName(x.name))).size>1?' · '+e.name:'')})); }
let CMP=[];
// seguimiento: cada visita es un punto de color con su número; la fecha va en la leyenda al pie
function cmpSomaPts(){ return CMP.map((e,i)=>e.S.ok? Object.assign({},e.S,{name:'',tipName:(i+1)+' · '+e.label,num:i+1,col:e.col,r:9}) : null).filter(Boolean); }
function cmpSomaLegend(pts){ return pts.map(p=>({col:p.col,text:p.tipName})); }
let CMP_SZ=false;
$('cmpSomaZoom').addEventListener('click',e=>{ const b=e.target.closest('[data-z]'); if(!b) return; CMP_SZ=b.dataset.z==='1'; [...$('cmpSomaZoom').children].forEach(x=>x.setAttribute('aria-pressed',x===b)); drawCompare(); });
function cmpPhSeries(g){ return CMP.map((e,i)=>({rows:phRows(e.P,e.K,g),col:e.col,open:false,name:e.label})); }
async function htmlToPdf(html,name){
  const box=document.createElement('div'); box.style.cssText='position:fixed;left:-10000px;top:0;width:794px'; box.innerHTML=html; document.body.appendChild(box);
  if(document.fonts&&document.fonts.ready) await document.fonts.ready;
  const pdf=new window.jspdf.jsPDF({unit:'mm',format:'a4',orientation:'portrait'}); const pages=[...box.querySelectorAll('.rp')];
  for(let i=0;i<pages.length;i++){ const cv=await window.html2canvas(pages[i],{scale:2,backgroundColor:'#ffffff',useCORS:true,logging:false}); if(i) pdf.addPage(); pdf.addImage(cv.toDataURL('image/jpeg',0.93),'JPEG',0,0,210,297); }
  box.remove(); await saveFile(name,pdf.output('blob'));
}

// ---------- institución y logotipo (se guardan en este navegador y salen en los reportes) ----------
const BRANDKEY='antro_brand_v1', BF=['bInst','bLab','bDept','bContact','bResp','bEval','bNivel'];
let BRAND={logo:''};
function loadBrand(){ if(store.ok) try{ const o=JSON.parse(localStorage.getItem(BRANDKEY)||'null'); if(o&&typeof o==='object') BRAND=Object.assign({logo:''},o); }catch(e){} applyBrandUI(); }
function saveBrand(){ if(store.ok) try{ localStorage.setItem(BRANDKEY,JSON.stringify(BRAND)); }catch(e){ $('bMsg').textContent='No se pudo guardar el logotipo: es demasiado grande para el almacenamiento del navegador.'; } }
function applyBrandUI(){
  BF.forEach(id=>{ $(id).value=BRAND[id]||''; });
  $('bPrev').innerHTML= BRAND.logo? `<img src="${BRAND.logo}" alt="Logotipo" style="max-height:56px;max-width:220px;display:block">` : '<span class="note">Sin logotipo</span>';
  $('bLogoDel').hidden=!BRAND.logo;
  const t=[BRAND.bLab,BRAND.bInst].filter(Boolean).join(' · ');
  $('hBrand').innerHTML=(BRAND.logo?`<img src="${BRAND.logo}" alt="" style="height:38px;width:auto;max-width:160px;display:block">`:'')+(t?`<span class="tag" style="text-transform:none;letter-spacing:.02em;font-size:13px">${esc(t)}</span>`:'');
  $('hBrand').hidden=!(BRAND.logo||t);
}
BF.forEach(id=>$(id).addEventListener('input',()=>{ BRAND[id]=$(id).value.trim(); saveBrand(); applyBrandUI(); }));
$('bLogo').addEventListener('change',e=>{ const f=e.target.files[0]; e.target.value=''; if(!f) return;
  const rd=new FileReader(); rd.onload=()=>{ const im=new Image(); im.onload=()=>{ // se reduce a 600 px de ancho máximo para que quepa en el almacenamiento
      const k=Math.min(1,600/(im.naturalWidth||600),240/(im.naturalHeight||240)), c=document.createElement('canvas'); c.width=Math.max(1,Math.round((im.naturalWidth||600)*k)); c.height=Math.max(1,Math.round((im.naturalHeight||240)*k));
      c.getContext('2d').drawImage(im,0,0,c.width,c.height); BRAND.logo=c.toDataURL('image/png'); saveBrand(); applyBrandUI(); $('bMsg').textContent='Logotipo guardado.'; };
    im.onerror=()=>{ $('bMsg').textContent='No se pudo leer la imagen. Usa PNG, JPG o SVG.'; }; im.src=rd.result; };
  rd.readAsDataURL(f); });
$('bLogoDel').addEventListener('click',()=>{ BRAND.logo=''; saveBrand(); applyBrandUI(); });
// completa antropometrista y nivel por defecto si están vacíos
function brandDefaults(){ if(!$('iEval').value&&BRAND.bEval) $('iEval').value=BRAND.bEval; if(!$('iNivel').value&&BRAND.bNivel) $('iNivel').value=BRAND.bNivel; }
// encabezado y pie de los reportes
function rHead(sub,right){
  const l1=BRAND.bLab||(BRAND.bInst?'':'Evaluación cineantropométrica'), l2=[BRAND.bDept,BRAND.bInst].filter(Boolean).join(' · ');
  return `<div class="top"><div class="br">${BRAND.logo?`<img src="${BRAND.logo}" alt="Logotipo">`:''}<div><b>${esc(l1||BRAND.bInst)}</b>${l2&&l1?`<br><span style="text-transform:none;letter-spacing:.02em">${esc(l2)}</span>`:''}</div></div><span style="text-align:right">${esc(sub)}<br><b>${esc(right)}</b></span></div>`;
}
// la línea de autoría es fija: no depende de la configuración de institución
const CREDIT=`Anthropos web v${APP_VERSION} · © 2026 Eduardo Báez San Martín · GPL-3.0`;
function rFoot(txt,n,NP){ const c=[BRAND.bContact,BRAND.bResp?'Responsable: '+BRAND.bResp:''].filter(Boolean).join(' · ');
  return `<div class="foot"><span>${c?esc(c)+'<br>':''}${CREDIT} · ${txt}</span><span>${n} / ${NP}</span></div>`; }


// ====================== Anthropos: protocolos, control de calidad y seguimiento ======================
// (este bloque se inserta dentro del cierre de app.js; usa A, $, fmt, sg, esc, M, R, C, CMP…)

// ---------- protocolos ----------
const PKEY='antro_protocols_v1', PCUR='antro_prot_cur_v1';
let UPROT=[], PROT=null, PDIRTY=false;
const protList=()=>PROTO.BUILTIN.concat(UPROT);
const protById=id=>protList().find(p=>p.id===id);
const measuredKeys=Mx=>ALLV.filter(k=>A.finalValue((Mx||M)[k]||[])!=null);
function loadProts(){ if(store.ok) try{ UPROT=JSON.parse(localStorage.getItem(PKEY)||'[]'); }catch(e){ UPROT=[]; }
  let cur=null; if(store.ok) try{ cur=localStorage.getItem(PCUR); }catch(e){}
  setProt(protById(cur)||PROTO.BUILTIN[0],true); }
function saveProts(){ if(store.ok) try{ localStorage.setItem(PKEY,JSON.stringify(UPROT)); }catch(e){} }
function setProt(p,silent){
  PROT=JSON.parse(JSON.stringify(p)); PROT.sectionsInd=PROT.sectionsInd||[]; PROT.sectionsCmp=PROT.sectionsCmp||[]; PROT.reps=PROT.reps||2; PROT.side=PROT.side||'derecho'; PROT.perfil=PROT.perfil||''; PDIRTY=false;
  $('iProt').value=p.id; if(store.ok) try{ localStorage.setItem(PCUR,p.id); }catch(e){}
  renderProt(); applyMeasureFilter(); if($('rsGroups').value==='prot') renderRsVars(); if(!silent) compute(); }
// al cargar una evaluación: su protocolo, o el integrado más pequeño que cubre lo medido
function protFromEval(){ const p=protById($('iProt').value)||PROTO.infer(measuredKeys()); setProt(p,true); }
const sexNow=()=>$('iSexo').value||'';
function secInd(){ return PROTO.reportSections(PROT,sexNow(),'ind'); }
function renderProt(){
  if(!PROT) return;
  const vs=PROT.vars, sex=sexNow();
  $('pSel').innerHTML=protList().map(p=>`<option value="${esc(p.id)}">${esc(p.name)}${p.builtin?'':' · propio'}</option>`).join('');
  $('pSel').value=PROT.id; $('pReps').value=String(PROT.reps); $('pSide').value=PROT.side||'derecho'; $('pPerfil').value=PROT.perfil||'';
  $('pDel').hidden=!!(protById(PROT.id)||{}).builtin||!protById(PROT.id);
  $('pTime').textContent=`${vs.length} variables · ~${Math.round(PROTO.minutes(vs,PROT.reps))} min`;
  $('pDesc').innerHTML=esc(PROT.description||'')+(PDIRTY?' <b style="color:var(--warn)">· modificado (guárdalo como protocolo propio para reutilizarlo)</b>':'');
  $('pCount').textContent=`(${vs.length})`;
  $('pVars').innerHTML=A.GROUPS.map(g=>`<div class="pgroup"><div class="tag">${g.name}</div><div class="chips">${g.vars.map(v=>`<button type="button" class="chipbtn" data-pv="${v[0]}" aria-pressed="${vs.indexOf(v[0])>=0}">${esc(v[1])}</button>`).join('')}</div></div>`).join('');
  $('pWant').innerHTML=PROTO.ANALYSES.map(a=>`<button type="button" class="chipbtn" data-pa="${a.id}">${esc(a.name)}</button>`).join('');
  const ICON={ok:'✅',parcial:'◐',no:'✖',sexo:'⚥'}, ord={ok:0,parcial:1,sexo:2,no:3};
  const rows=PROTO.ANALYSES.map(a=>Object.assign({a},PROTO.status(a,vs,sex))).sort((x,y)=>ord[x.st]-ord[y.st]);
  $('pMatch').innerHTML='<tbody>'+rows.map(r=>`<tr><td style="width:28px">${ICON[r.st]}</td><td style="white-space:normal">${esc(r.a.name)}</td><td class="wrap" style="min-width:140px">${
    r.st==='sexo'? 'solo '+(r.a.sex==='M'?'hombres':'mujeres') : r.miss.length? esc(r.miss.map(k=>A.VAR[k]?A.VAR[k].name:k).join(', '))+(r.a.needsAge?' · requiere edad':'') : (r.a.needsAge?'requiere edad':'')}</td><td>${r.st==='parcial'?`<button class="btn sm" data-pfix="${r.a.id}">Completar</button>`:''}</td></tr>`).join('')+'</tbody>';
  const avI=PROTO.sectionsFor(vs,sex,'ind'), avC=PROTO.sectionsFor(vs,sex,'cmp');
  const chk=(list,chosen,kind,names)=>`<span class="note" style="width:100%">${kind==='ind'?'Informe individual':'Informe de seguimiento'}:</span>`+list.map(s=>`<label><input type="checkbox" data-sec="${kind}" value="${s}" ${!chosen.length||chosen.indexOf(s)>=0?'checked':''}> ${names[s]}</label>`).join('');
  $('pSecInd').innerHTML=chk(avI,PROT.sectionsInd,'ind',PROTO.SECTIONS_IND);
  $('pSecCmp').innerHTML=chk(avC,PROT.sectionsCmp,'cmp',PROTO.SECTIONS_CMP);
  applySectionVisibility();
}
function touchProt(){ PDIRTY=true; renderProt(); applyMeasureFilter(); schedule(); }
$('pSel').addEventListener('change',()=>{ const p=protById($('pSel').value); if(p) setProt(p); });
$('pReps').addEventListener('change',()=>{ PROT.reps=+$('pReps').value; renderProt(); });
$('pSide').addEventListener('change',()=>{ PROT.side=$('pSide').value; PDIRTY=true; renderProt(); renderCompare(); });
$('pPerfil').addEventListener('change',()=>{ PROT.perfil=$('pPerfil').value; PDIRTY=true; renderProt(); compute(); });
$('secProt').addEventListener('click',e=>{
  const b=e.target.closest('button'); if(!b) return;
  if(b.dataset.pv){ const k=b.dataset.pv, i=PROT.vars.indexOf(k); if(i>=0) PROT.vars.splice(i,1); else PROT.vars.push(k); PROT.vars=ALLV.filter(x=>PROT.vars.indexOf(x)>=0); touchProt(); }
  else if(b.dataset.pa||b.dataset.pfix){ const a=PROTO.BY[b.dataset.pa||b.dataset.pfix]; PROT.vars=ALLV.filter(x=>PROT.vars.indexOf(x)>=0||a.needs.indexOf(x)>=0); touchProt(); }
});
$('pAllOn').addEventListener('click',()=>{ PROT.vars=ALLV.slice(); touchProt(); });
$('pAllOff').addEventListener('click',()=>{ PROT.vars=[]; touchProt(); });
['pSecInd','pSecCmp'].forEach(id=>$(id).addEventListener('change',()=>{
  PROT.sectionsInd=[...$('pSecInd').querySelectorAll('input:checked')].map(x=>x.value);
  PROT.sectionsCmp=[...$('pSecCmp').querySelectorAll('input:checked')].map(x=>x.value); PDIRTY=true; renderProt(); renderCompare(); }));
$('pSave').addEventListener('click',()=>{
  const nm=(window.prompt('Nombre del protocolo propio:',PROT.builtin||!protById(PROT.id)? PROT.name+' (propio)' : PROT.name)||'').trim(); if(!nm) return;
  const own=UPROT.find(p=>p.id===PROT.id), p=Object.assign({},PROT,{name:nm,builtin:false});
  if(!own||own.name!==nm) p.id='u_'+uid();
  UPROT=UPROT.filter(x=>x.id!==p.id).concat([p]); saveProts(); setProt(p,true); setMsg(`Protocolo «${nm}» guardado en este navegador.`); });
$('pDel').addEventListener('click',()=>{ if(!window.confirm('¿Eliminar este protocolo propio?')) return; UPROT=UPROT.filter(x=>x.id!==PROT.id); saveProts(); setProt(PROTO.BUILTIN[0]); });
// planilla de registro (.xlsx): misma estructura que la versión de escritorio; se llena y se vuelve a cargar
$('pTpl').addEventListener('click',()=>{
  if(!PROT.vars.length){ setMsg('El protocolo no tiene variables.',true); return; }
  const aoa=[[TPL_MARK,PROT.id],[null,'Registro antropométrico · '+PROT.name],[null,`${PROT.vars.length} variables · ${PROT.reps} medidas por sitio (3.ª si la diferencia supera la tolerancia) · ~${Math.round(PROTO.minutes(PROT.vars,PROT.reps))} min`]];
  TPL_HEAD.forEach(([l,id])=>{ const v=$(id).value; aoa.push([null,l, id==='iNac'||id==='iFecha'? fdate(v).replace('—','') : v]); });
  while(aoa.length<TPL_ROW-2) aoa.push([]);
  aoa.push([null,'Variable','Unidad','M1','M2','M3']);
  let last=null; PROT.vars.forEach(k=>{ const g=A.GROUPS.find(G=>G.id===A.VAR[k].group); if(g.id!==last){ aoa.push([null,g.name.toUpperCase()]); last=g.id; } const m=M[k]||[]; aoa.push([k,A.VAR[k].name,A.VAR[k].unit,m[0]??null,m[1]??null,m[2]??null]); });
  aoa.push([]); aoa.push([null,'Observaciones']);
  const ws=XLSX.utils.aoa_to_sheet(aoa); ws['!cols']=[{wch:6},{wch:34},{wch:8},{wch:11},{wch:11},{wch:11}];
  const wb=XLSX.utils.book_new(); XLSX.utils.book_append_sheet(wb,ws,'Registro');
  const out=XLSX.write(wb,{type:'array',bookType:'xlsx'});
  saveFile(`registro_${slug(PROT.name)}.xlsx`,new Blob([out],{type:'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'})); });
// la tabla de medidas muestra solo las variables del protocolo (y las ya medidas)
function applyMeasureFilter(){
  const all=$('mAll').checked, show={}; (PROT?PROT.vars:ALLV).forEach(k=>show[k]=1); measuredKeys().forEach(k=>show[k]=1);
  const tb=$('mTable').tBodies[0]; let grp=null, any=false;
  [...tb.rows].forEach(tr=>{ if(tr.classList.contains('grp')){ if(grp) grp.hidden=!any; grp=tr; any=false; return; }
    const vis=all||!!show[tr.dataset.r]; tr.hidden=!vis; if(vis) any=true; });
  if(grp) grp.hidden=!any;
}
$('mAll').addEventListener('change',applyMeasureFilter);
// secciones de resultados en pantalla según el informe tipo del protocolo
function applySectionVisibility(){
  if(!PROT) return; const s=secInd();
  [['secKerr','kerr'],['secEq','ecuaciones'],['secSoma','soma'],['secPh','phantom']].forEach(([id,k])=>{ const el=$(id); if(el) el.hidden=s.indexOf(k)<0; });
  draw();
}
// numeración correlativa de los pasos (se insertó el paso «Protocolo»)
document.querySelectorAll('h2 .n').forEach((n,i)=>{ n.textContent=String(i+1); });

// ---------- control de calidad ----------
function renderQC(){
  const has=measuredKeys().length>0, wanted=PROT? PROTO.available(PROT.vars).filter(x=>x==='kerr'||x==='soma') : ['kerr'];
  const W=has? PARSE_WARN.concat(A.validate(valuesOf(),$('iSexo').value||null,wanted).filter(w=>PARSE_WARN.indexOf(w)<0)) : [];
  const box=$('qcBox'); box.hidden=!W.length;
  box.innerHTML=W.length? '<b>Control de calidad de los datos</b><ul style="margin:4px 0 0 18px;padding:0">'+W.map(w=>`<li>${esc(w)}</li>`).join('')+'</ul>' : '';
}

// ---------- evaluadores y fiabilidad test-retest (error típico de Hopkins) ----------
const EVKEY='antro_evaluadores_v1';
let EVS=[], RS=null;                       // evaluadores; estudio en preparación {sujetos:[…]}
const REL_CACHE={};
function loadEvs(){ try{ const o=JSON.parse(localStorage.getItem(EVKEY)||'[]'); if(Array.isArray(o)) EVS=o.filter(e=>e&&e.id); }catch(e){} }
function saveEvs(){ try{ localStorage.setItem(EVKEY,JSON.stringify(EVS)); }catch(e){ toast('No se pudo guardar: el almacenamiento del navegador está lleno. Exporta la base.'); } }
const evById=id=>EVS.find(e=>e.id===id);
const evByName=n=>n? EVS.find(e=>normName(e.nombre)===normName(n)) : null;
function activeStudy(ev){ if(!ev||!ev.estudios||!ev.estudios.length) return null; return ev.estudios.find(s=>s.id===ev.activo)||ev.estudios.slice().sort((a,b)=>(a.fecha||'').localeCompare(b.fecha||'')).pop(); }
function relOf(ev){ const st=activeStudy(ev); if(!st) return null; const key=st.id+'|'+$('tol').value+'|'+$('oAdj').checked;
  if(!REL_CACHE[key]){ const r=A.analyzeStudy(st,$('tol').value,$('oAdj').checked); r.label=`error típico (Hopkins) · ${ev.nombre} · n = ${r.n} · ${st.fecha||''}`; REL_CACHE[key]=r; }
  return REL_CACHE[key]; }
function curEv(){ return evById($('rvSel').value); }
function renderEvs(){
  const cur=$('rvSel').value||(evByName(BRAND.bEval)||EVS[0]||{}).id||'';
  $('rvSel').innerHTML=EVS.length? EVS.map(e=>`<option value="${e.id}">${esc(e.nombre)}${e.nivel?' · ISAK '+esc(e.nivel):''} · ${(e.estudios||[]).length} estudio(s)</option>`).join('') : '<option value="">(crea un evaluador)</option>';
  if(evById(cur)) $('rvSel').value=cur;
  const ev=curEv(); ['rvEdit','rvDel','rvCmd','rsDetect','rsTpl','rsUsePaste'].forEach(id=>$(id).disabled=!ev); $('rsFile').disabled=!ev;
  $('rvCmd').checked=!ev||ev.cmd!==false;
  const act=activeStudy(ev);
  $('rvStudies').innerHTML= !ev? '<p class="note">Crea un evaluador para registrar su estudio test-retest.</p>' :
    !(ev.estudios||[]).length? '<p class="note">Este evaluador aún no tiene estudio test-retest: sus informes usan el ETM de las réplicas o la tolerancia ISAK.</p>' :
    '<div class="tablewrap"><table class="res"><thead><tr><th>Estudio</th><th class="num">Sujetos</th><th class="num">Días</th><th>Descripción</th><th></th></tr></thead><tbody>'+
    ev.estudios.slice().sort((a,b)=>(b.fecha||'').localeCompare(a.fecha||'')).map(s=>{ const r=A.analyzeStudy(s,$('tol').value,$('oAdj').checked), on=act&&act.id===s.id;
      return `<tr><td>${on?'<span class="chip ok">en uso</span> ':''}${esc(fdate(s.fecha))}</td><td class="num">${r.n}</td><td class="num">${r.k}</td><td>${esc(s.descripcion||'')}</td><td class="row" style="gap:4px;flex-wrap:wrap">${on?'':`<button class="btn sm" data-rsact="${s.id}">Usar</button>`}<button class="btn sm" data-rsview="${s.id}">Ver</button><button class="btn sm" data-rspdf="${s.id}">Certificado PDF</button><button class="btn sm" data-rsjson="${s.id}">JSON</button><button class="btn sm" data-rsdel="${s.id}">Eliminar</button></td></tr>`; }).join('')+'</tbody></table></div><div id="rvView" class="stack"></div>';
  fillCmpEv();
}
$('rvSel').addEventListener('change',()=>{ renderEvs(); renderCompare(); });
$('rvNew').addEventListener('click',()=>{ const n=(prompt('Nombre del antropometrista',EVS.length?'':(BRAND.bEval||''))||'').trim(); if(!n) return;
  if(evByName(n)){ toast('Ya existe un evaluador con ese nombre.'); return; }
  const lv=(prompt('Nivel ISAK (1–4, opcional)',BRAND.bNivel||'')||'').trim();
  const ev={id:uid(),nombre:n,nivel:lv,cmd:true,activo:null,estudios:[]}; EVS.push(ev); saveEvs(); $('rvSel').innerHTML=`<option value="${ev.id}"></option>`; $('rvSel').value=ev.id; renderEvs(); });
$('rvEdit').addEventListener('click',()=>{ const ev=curEv(); if(!ev) return; const n=(prompt('Nombre',ev.nombre)||'').trim(); if(!n) return; const lv=prompt('Nivel ISAK',ev.nivel||''); ev.nombre=n; if(lv!=null) ev.nivel=lv.trim(); saveEvs(); renderEvs(); });
$('rvDel').addEventListener('click',e=>{ const ev=curEv(), b=e.target; if(!ev) return;
  if(b.dataset.armed!=='1'){ b.dataset.armed='1'; b.textContent='¿Eliminar evaluador y estudios? Confirma'; b.classList.add('primary'); setTimeout(()=>{ b.dataset.armed=''; b.textContent='Eliminar'; b.classList.remove('primary'); },4000); return; }
  EVS=EVS.filter(x=>x.id!==ev.id); saveEvs(); $('rvSel').value=''; b.dataset.armed=''; b.textContent='Eliminar'; b.classList.remove('primary'); renderEvs(); renderCompare(); });
$('rvCmd').addEventListener('change',()=>{ const ev=curEv(); if(!ev) return; ev.cmd=$('rvCmd').checked; saveEvs(); fillCmpEv(); renderCompare(); });
$('rvStudies').addEventListener('click',async e=>{ const b=e.target.closest('button'); if(!b) return; const ev=curEv(); if(!ev) return;
  const id=b.dataset.rsact||b.dataset.rsview||b.dataset.rspdf||b.dataset.rsjson||b.dataset.rsdel, s=(ev.estudios||[]).find(x=>x.id===id); if(!s) return;
  if(b.dataset.rsact){ ev.activo=s.id; saveEvs(); renderEvs(); renderCompare(); }
  else if(b.dataset.rsview){ const r=A.analyzeStudy(s,$('tol').value,$('oAdj').checked); $('rvView').innerHTML=relResultsHTML(r); drawForest($('rvView').querySelector('.ech'),r.raw); }
  else if(b.dataset.rsjson) saveFile(`fiabilidad_${slug(ev.nombre)}_${s.fecha||''}.json`,new Blob([JSON.stringify(s,null,1)],{type:'application/json'}));
  else if(b.dataset.rspdf){ toast('Generando el certificado…'); try{ await htmlToPdf(buildRelReport(ev,s),`fiabilidad_${slug(ev.nombre)}_${s.fecha||''}.pdf`); }catch(err){ toast('No se pudo generar el PDF ('+(err&&err.message||err)+').'); } }
  else if(b.dataset.rsdel){ if(b.dataset.armed!=='1'){ b.dataset.armed='1'; b.textContent='¿Eliminar? Confirma'; b.classList.add('primary'); return; }
    ev.estudios=ev.estudios.filter(x=>x.id!==s.id); if(ev.activo===s.id) ev.activo=null; saveEvs(); renderEvs(); renderCompare(); } });

// resultados (tabla + gráfico) de un estudio analizado
function relParts(r){
  const row=(lab,unit,x,tol)=>`<tr><td>${esc(lab)}</td><td class="num">${x.n}</td><td class="num">${fmt(x.media,2)}</td><td class="num">${fmt(x.te,3)} ${unit}</td><td class="num${tol&&x.overTol?' bad':''}"><b>${fmt(x.pct,2)} %</b>${x.log?' ᴸ':''}<br><span class="note">${fmt(x.pctLo,2)}–${fmt(x.pctHi,2)}</span></td>${tol?`<td class="num">≤ ${fmt(x.tol,1)} %</td>`:''}<td class="num">${sg(x.sesgo,2)}<br><span class="note">${sg(x.sesgoLo,2)} a ${sg(x.sesgoHi,2)}</span></td><td class="num">${fmt(x.icc,3)}</td><td class="num"><b>±${fmt(x.cmd,2)}</b> ${unit}</td><td>${tol&&x.overTol?'<span class="chip warn">supera la tolerancia</span> ':''}${x.sesgoRel?'<span class="chip warn">sesgo entre días</span>':''}</td></tr>`;
  const th=tol=>`<thead><tr><th>Variable</th><th class="num">n</th><th class="num">Media</th><th class="num">TE</th><th class="num">TE % (IC 90 %)</th>${tol?'<th class="num">Tolerancia ISAK</th>':''}<th class="num">Sesgo (IC 95 %)</th><th class="num">CCI</th><th class="num">CMD95</th><th></th></tr></thead>`;
  const raw=[]; A.GROUPS.forEach(G=>{ const ks=G.vars.map(v=>v[0]).filter(k=>r.raw[k]); if(!ks.length) return; raw.push(`<tr class="grp"><td colspan="10">${esc(G.name)}</td></tr>`); ks.forEach(k=>raw.push(row(A.VAR[k].name,A.VAR[k].unit,r.raw[k],true))); });
  const der=A.METRICS.filter(m=>r.derived[m.key]).map(m=>row(m.label+(m.unit?' ('+m.unit+')':''),'',r.derived[m.key],false));
  return {thRaw:th(true),thDer:th(false),raw,der};
}
function relResultsHTML(r){
  if(r.n<A.MIN_N) return `<p class="msg warn">Hay ${r.n} sujeto(s) con datos en 2 días o más; se necesitan al menos ${A.MIN_N}.</p>`;
  const P=relParts(r), over=Object.keys(r.raw).filter(k=>r.raw[k].overTol).length;
  return `${r.n<A.GOOD_N?`<p class="msg warn">Estimación preliminar: con ${r.n} sujetos el IC del error típico es amplio. Amplía a 10–20 sujetos.</p>`:''}
    <div class="kpis">${kpi('Sujetos',r.n,r.k+' días',C.c1)}${kpi('Variables medidas',Object.keys(r.raw).length,'',C.c1)}${kpi('Sobre la tolerancia ISAK',over,'',over?C.warn:C.ok)}</div>
    <div class="tablewrap"><table class="res">${P.thRaw}<tbody>${P.raw.join('')}</tbody></table></div>
    <p class="note">ᴸ: TE % como coeficiente de variación (logaritmos). Bajo el TE % aparece su IC 90 %.</p>
    <div class="ech" role="img" style="height:${Math.max(260,22*Object.keys(r.raw).length+90)}px" aria-label="Error típico frente a la tolerancia ISAK"></div>
    ${P.der.length?`<h3>Variables derivadas: error típico directo (se usa en el seguimiento en vez de la propagación)</h3><div class="tablewrap"><table class="res">${P.thDer}<tbody>${P.der.join('')}</tbody></table></div>`:''}`;
}
function drawForest(el,raw){
  if(!el) return; const ks=Object.keys(A.VAR).filter(k=>raw[k]&&isF(raw[k].pct)); if(!ks.length) return echEmpty(el,'Sin datos');
  const ch=ech(el,()=>drawForest(el,raw)); el.__draw=t=>drawForest(t,raw);
  const names=ks.map(k=>A.VAR[k].name), hi=Math.max(...ks.map(k=>Math.max(raw[k].pctHi||0,raw[k].tol)));
  ch.setOption({animation:!SNAP,grid:{left:8,right:20,top:30,bottom:30,containLabel:true},legend:{top:0,textStyle:{color:C.muted,fontFamily:EF.sans,fontSize:11}},
    tooltip:echTip({trigger:'item',formatter:p=>{ const k=ks[p.dataIndex], x=raw[k]; return tBox(esc(A.VAR[k].name),C.ink,[tRow('TE %',fmt(x.pct,2)+' %'),tRow('IC 90 %',fmt(x.pctLo,2)+'–'+fmt(x.pctHi,2)),tRow('Tolerancia',fmt(x.tol,1)+' %'),tRow('n',x.n)]); }}),
    yAxis:{type:'category',inverse:true,data:names,axisLine:{lineStyle:{color:C.line}},axisTick:{show:false},axisLabel:{color:C.ink,fontFamily:EF.sans,fontSize:11}},
    xAxis:Object.assign(echAxis(),{type:'value',min:0,max:+(hi*1.15).toFixed(2),name:'error típico (% del valor)',nameLocation:'middle',nameGap:24,nameTextStyle:{color:C.muted,fontFamily:EF.sans}}),
    series:[{type:'custom',name:'IC 90 %',renderItem:(p,api)=>{ const a=api.coord([api.value(0),api.value(2)]), b=api.coord([api.value(1),api.value(2)]); return {type:'line',shape:{x1:a[0],y1:a[1],x2:b[0],y2:b[1]},style:{stroke:C.muted,lineWidth:1.5}}; },
        data:ks.map((k,i)=>[raw[k].pctLo,raw[k].pctHi,i]),encode:{x:[0,1],y:2},itemStyle:{color:C.muted},z:1},
      {type:'scatter',name:'tolerancia ISAK',symbol:'rect',symbolSize:[3,14],itemStyle:{color:C.muted},data:ks.map((k,i)=>[raw[k].tol,i]),z:2},
      {type:'scatter',name:'error típico %',symbolSize:10,itemStyle:{color:C.c1},data:ks.map((k,i)=>({value:[raw[k].pct,i],itemStyle:{color:raw[k].overTol?C.warn:C.c1,borderColor:C.surface,borderWidth:2}})),z:3}]},{notMerge:true});
}

// ---- preparación de un estudio nuevo
function rsMsg(t,warn){ const m=$('rsMsg'); m.textContent=t; m.classList.toggle('warn',!!warn); }
function rsRender(){
  if(!RS||!RS.sujetos.length){ $('rsRes').innerHTML=''; $('rsSave').disabled=true; return; }
  const r=A.analyzeStudy(RS,$('tol').value,$('oAdj').checked);
  $('rsRes').innerHTML=relResultsHTML(r); drawForest($('rsRes').querySelector('.ech'),r.raw); $('rsSave').disabled=r.n<A.MIN_N;
}
// planilla maestra test-retest: mismas columnas que pfk/reliability.build_template (sirve en escritorio y web)
const TR_MARK='ANTHROPOS-TEST-RETEST v1'; let RS_OFF=new Set();
function relGroups(){ return $('rsGroups').value.split(','); }
function relBaseKeys(){ if($('rsGroups').value==='prot') return ALLV.filter(k=>PROT&&PROT.vars.indexOf(k)>=0);
  const gs=relGroups(); return A.GROUPS.filter(G=>gs.indexOf(G.id)>=0).reduce((a,G)=>a.concat(G.vars.map(v=>v[0])),[]); }
function relKeys(){ return relBaseKeys().filter(k=>!RS_OFF.has(k)); }
function renderRsVars(){ $('rsVars').innerHTML=relBaseKeys().map(k=>`<button type="button" class="chipbtn" data-rk="${k}" aria-pressed="${!RS_OFF.has(k)}">${esc(A.VAR[k].name)}</button>`).join(''); }
$('rsGroups').addEventListener('change',()=>{ RS_OFF=new Set(); renderRsVars(); });
$('rsVars').addEventListener('click',e=>{ const b=e.target.closest('[data-rk]'); if(!b) return; const k=b.dataset.rk; RS_OFF.has(k)? RS_OFF.delete(k) : RS_OFF.add(k); renderRsVars(); });
function trColumns(keys,days,reps){ const c=['sujeto','sexo','nacimiento','edad']; for(let d=1;d<=days;d++) c.push('fecha_d'+d);
  keys.forEach(k=>{ for(let d=1;d<=days;d++){ if(reps===1) c.push(`${k}_d${d}`); else for(let r=1;r<=reps;r++) c.push(`${k}_d${d}_m${r}`); } }); return c; }
function trLabel(c){ const F={sujeto:'Sujeto (nombre o código)',sexo:'Sexo (M/F)',nacimiento:'Fecha de nacimiento',edad:'Edad (años; si no hay fecha de nacimiento)'};
  if(F[c]) return F[c]; if(/^fecha_d/.test(c)) return 'Fecha del día '+c.slice(7); const m=/^(\w+?)_d(\d)(?:_m(\d))?$/.exec(c);
  return m&&A.VAR[m[1]]? `${A.VAR[m[1]].name} (${A.VAR[m[1]].unit}) · día ${m[2]}${m[3]?' · M'+m[3]:''}` : c; }
$('rsDetect').addEventListener('click',()=>{ const ev=curEv(); if(!ev) return; const maxd=Math.max(1,+$('rsMax').value||14), only=$('rsOnly').checked;
  const by={}; dbAll().forEach(r=>{ const inf=r.info||{}; if(only&&inf.iEval&&normName(inf.iEval)!==normName(ev.nombre)) return; const d=recDate(r); if(!d) return; (by[normName(inf.iNombre)]=by[normName(inf.iNombre)]||[]).push(r); });
  const subs=[]; Object.keys(by).sort().forEach(k=>{ const rs=by[k].sort((a,b)=>recDate(a).localeCompare(recDate(b))); let pair=null;
    for(let i=0;i<rs.length&&!pair;i++) for(let j=i+1;j<rs.length;j++){ const dd=(dateOf(recDate(rs[j]))-dateOf(recDate(rs[i])))/864e5; if(dd>=1&&dd<=maxd){ pair=[rs[i],rs[j]]; break; } }
    if(!pair) return; const e0=evalRecord(pair[0]), e1=evalRecord(pair[1]); const clean=V=>{ const o={}; Object.keys(V).forEach(x=>{ if(isF(V[x])) o[x]=V[x]; }); return o; };
    subs.push({id:e0.name,sexo:e0.sexo||'',edad:e0.edad,fechas:[e0.date,e1.date],dias:[clean(e0.V),clean(e1.V)]}); });
  if(!subs.length){ rsMsg(`No hay evaluados medidos dos veces con 1 a ${maxd} días de diferencia${only?' por '+ev.nombre+' (revisa el campo «Antropometrista»)':''}.`,true); return; }
  RS={sujetos:subs}; rsMsg(`${subs.length} sujeto(s) con dos evaluaciones en la base.`, subs.length<A.MIN_N); rsRender(); });
$('rsTpl').addEventListener('click',()=>{ const ev=curEv(), ks=relKeys(); if(!ks.length){ rsMsg('Elige al menos una variable.',true); return; }
  const days=+$('rsDays').value||2, reps=+$('rsReps').value||2, cols=trColumns(ks,days,reps);
  const rows=[[TR_MARK,`${days} días · ${reps} medida(s) por día`,ev?ev.nombre:''],cols,cols.map(trLabel)].concat([...Array(20)].map((_,i)=>['S'+(i+1)]));
  const ws=XLSX.utils.aoa_to_sheet(rows); ws['!cols']=cols.map((c,i)=>({wch:i<4+days?16:12})); ws['!freeze']={xSplit:1,ySplit:3};
  const info=XLSX.utils.aoa_to_sheet([['Planilla maestra · estudio test-retest de Anthropos'],[''],[`1. Mide a cada sujeto en ${days} días distintos (idealmente 10–20 sujetos o más; mínimo 5).`],
    [`2. Anota ${reps} medida(s) por variable cada día`+(reps>1?': el valor del día es la media de 2 o la mediana de 3.':'.')],['3. Sexo (M/F) y fecha de nacimiento o edad permiten calcular el error típico de Σ6, masas de Kerr y somatotipo.'],
    ['4. No cambies la fila 2 (códigos de columna). Puedes agregar filas de sujetos al final.'],['5. En Anthropos: Evaluadores y fiabilidad → Nuevo estudio → Cargar planilla completada.'],[''],['Unidades: masa en kg; tallas, perímetros, diámetros y longitudes en cm; pliegues en mm.']]);
  info['!cols']=[{wch:110}]; const wb=XLSX.utils.book_new(); XLSX.utils.book_append_sheet(wb,ws,'Test-retest'); XLSX.utils.book_append_sheet(wb,info,'Instrucciones');
  const out=XLSX.write(wb,{bookType:'xlsx',type:'array'}); saveFile(`planilla_test-retest_${slug(ev?ev.nombre:'')}.xlsx`,new Blob([out],{type:'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'})); });
function rsFromRows(rows){
  const isCode=c=>{ const m=/^(\w+?)_d(\d)(?:_m(\d))?$/.exec(String(c||'').trim()); return m&&A.VAR[m[1]]? m : null; };
  const hi=rows.findIndex(r=>r&&r.some(isCode)); if(hi<0){ rsMsg('No encuentro la fila de códigos (sujeto, sexo, tri_d1_m1…). Usa la planilla maestra.',true); return; }
  const H=rows[hi].map(c=>String(c||'').trim()), ix=n=>H.findIndex(h=>h.toLowerCase()===n), iS=ix('sujeto'), iX=ix('sexo'), iE=ix('edad'), iN=ix('nacimiento');
  const cols=H.map((h,i)=>{ const m=isCode(h); return m? {i,k:m[1],d:+m[2]-1,m:m[3]?+m[3]-1:0} : null; }).filter(Boolean);
  const subs=[], warns=[]; rows.slice(hi+1).forEach((r,ri)=>{ if(!r) return; if(typeof r[0]==='string'&&/^(Sujeto|Masa|Estatura)/.test(r[0])&&!isF(num(r[0]))) return;
    const reps=[]; cols.forEach(c=>{ const v=num(r[c.i]); if(!isF(v)) return; const d=(reps[c.d]=reps[c.d]||{}); (d[c.k]=d[c.k]||[null,null,null])[c.m]=v; });
    const dias=reps.map(d=>{ const o={}; Object.keys(d||{}).forEach(k=>{ const f=A.finalValue(d[k]); if(isF(f)) o[k]=f; }); return o; });
    if(dias.filter(d=>d&&Object.keys(d).length).length<2) return; const sx=String(r[iX]||'').trim().toUpperCase().slice(0,1);
    const fechas=dias.map((_,d)=>{ const j=ix('fecha_d'+(d+1)); return j>=0? parseDate(r[j]) : ''; });
    const nac=iN>=0? parseDate(r[iN]) : '', age=nac&&fechas[0]? A.ageOf(dateOf(nac),dateOf(fechas[0])) : (iE>=0&&isF(num(r[iE]))?num(r[iE]):null);
    const name=String((iS>=0&&r[iS]!=null&&r[iS]!=='')? r[iS] : 'S'+(subs.length+1)), fx=fechas.filter(Boolean);
    if(fx.length>=2&&new Set(fx).size<fx.length) warns.push(`Fila ${hi+ri+2} (${name}): dos días con la misma fecha; el test-retest pide días distintos.`);
    subs.push({id:name,sexo:sx==='M'||sx==='F'?sx:'',edad:age,fechas,dias:dias.map(d=>d||{})}); });
  RS={sujetos:subs}; rsMsg((subs.length? `${subs.length} sujeto(s) leídos de la planilla.` : 'La planilla no tiene sujetos con datos en dos días.')+(warns.length?' '+warns.join(' '):''), subs.length<A.MIN_N||warns.length>0); rsRender();
}
$('rsFile').addEventListener('change',async e=>{ const f=e.target.files[0]; e.target.value=''; if(!f) return;
  try{ const wb=XLSX.read(await f.arrayBuffer(),{type:'array'}); rsFromRows(XLSX.utils.sheet_to_json(wb.Sheets[wb.SheetNames[0]],{header:1,raw:true})); }catch(err){ rsMsg('No se pudo leer el archivo.',true); } });
$('rsUsePaste').addEventListener('click',()=>{ const lines=$('rsPaste').value.split(/\r?\n/).filter(l=>l.trim()); if(lines.length) rsFromRows(lines.map(l=>l.split(/\t|;/))); });
$('rsClear').addEventListener('click',()=>{ RS=null; rsMsg('Sin datos todavía.'); rsRender(); });
$('rsSave').addEventListener('click',()=>{ const ev=curEv(); if(!ev||!RS) return;
  const s={id:uid(),fecha:$('rsFecha').value||new Date().toISOString().slice(0,10),intervalo:$('rsInt').value.trim(),descripcion:$('rsDesc').value.trim(),sujetos:RS.sujetos};
  (ev.estudios=ev.estudios||[]).push(s); ev.activo=s.id; saveEvs(); RS=null; rsMsg('Estudio guardado. Ya se usa en los informes de seguimiento de este evaluador.'); rsRender(); renderEvs(); renderCompare(); });

// certificado de fiabilidad (PDF A4)
function buildRelReport(ev,s){
  const r=A.analyzeStudy(s,$('tol').value,$('oAdj').checked), FOOT='\u0000FOOT\u0000';
  const head=rHead('Fiabilidad del evaluador',ev.nombre);
  const forest=withLight(()=>echSnap(d=>drawForest(d,r.raw),700,Math.max(300,20*Object.keys(r.raw).length+90)));
  const P=relParts(r), fix=h=>h.replace(/class="num/g,'class="n').replace(/<span class="chip warn">/g,'<span class="na">').replace(/<span class="note">/g,'<span style="color:#556273;font-size:9.5px">').replace(/supera la tolerancia/g,'&gt; tol.').replace(/sesgo entre días/g,'sesgo');
  const chunk=(rows,n)=>{ const out=[]; for(let i=0;i<rows.length;i+=n) out.push(rows.slice(i,i+n)); return out; };
  const pages=[`<section class="rp">${head}<h1>Estudio test-retest</h1>
    <div class="info"><div><span>Evaluador</span><b>${esc(ev.nombre)}${ev.nivel?' · ISAK '+esc(ev.nivel):''}</b></div><div><span>Fecha</span><b>${esc(fdate(s.fecha))}</b></div><div><span>Sujetos</span><b>${r.n}</b></div><div><span>Días</span><b>${r.k}${s.intervalo?' · '+esc(s.intervalo):''}</b></div></div>
    ${r.n<A.GOOD_N?`<p class="note"><b>Estimación preliminar:</b> con ${r.n} sujetos el IC del error típico es amplio; se recomienda ampliar a 10–20 sujetos.</p>`:''}
    ${s.descripcion?`<p class="note">${esc(s.descripcion)}</p>`:''}
    <h2>Método</h2><p class="note">Cada sujeto se midió en días distintos; por día se usó el valor final de las réplicas. Error típico (TE): DE residual del ANOVA sujeto × día; con 2 días, TE = DE(día 2 − día 1)/√2 (Hopkins, 2000). A diferencia del ETM de ISAK, no incluye el cambio sistemático entre días, que se informa como sesgo. En pliegues y sumatorias el TE se expresa como coeficiente de variación (logaritmos). IC 90 % del TE por χ²; IC 95 % del sesgo por t. CCI(3,1). CMD95 = 1,96 · √2 · TE: el cambio mínimo que, entre dos evaluaciones de este evaluador, supera el error de medida con 95 % de confianza.</p>
    <h2>Error típico frente a la tolerancia ISAK</h2><img src="${forest}" alt="Error típico por variable" style="width:100%">${FOOT}</section>`];
  chunk(P.raw,19).forEach((rows,i)=>pages.push(`<section class="rp">${head}<h2>Error típico por variable medida${i?' (continuación)':''}</h2><table>${fix(P.thRaw)}<tbody>${fix(rows.join(''))}</tbody></table><p class="note">ᴸ: TE % como coeficiente de variación (logaritmos). Bajo cada valor, su intervalo de confianza.</p>${FOOT}</section>`));
  chunk(P.der,19).forEach((rows,i)=>pages.push(`<section class="rp">${head}<h2>Variables derivadas: error típico directo${i?' (continuación)':''}</h2><p class="note">Calculado directamente sobre cada resultado (no propagado). Estos CMD95 son los que Anthropos usa en el seguimiento de las evaluaciones de este evaluador.</p><table>${fix(P.thDer)}<tbody>${fix(rows.join(''))}</tbody></table>${FOOT}</section>`));
  pages[pages.length-1]=pages[pages.length-1].replace(FOOT,'<p class="note">Referencias: Hopkins WG (2000). Measures of reliability in sports medicine and science. Sports Med 30(1):1‑15. Perini TA et al. (2005). Rev Bras Med Esporte 11(1):81‑85.</p>'+FOOT);
  return `<style>${REPORT_CSS}</style>`+pages.map((p,i)=>p.replace(FOOT,rFoot('Error típico de Hopkins calculado con Anthropos.',i+1,pages.length))).join('');
}

// selector del evaluador en la comparación
function fillCmpEv(){ const sel=$('cmpEv'), cur=sel.value;
  sel.innerHTML=EVS.map(e=>{ const st=activeStudy(e); return `<option value="${e.id}">${esc(e.nombre)} · ${st?'estudio test-retest n = '+st.sujetos.length+' ('+fdate(st.fecha)+')':'sin estudio test-retest'}</option>`; }).join('')+'<option value="">Sin estudio propio (réplicas M1–M3 / tolerancia ISAK)</option>';
  if(cur&&evById(cur)) sel.value=cur; }
let CMP_EVSET=false;
function cmpGuessEv(E){ const ns=[...new Set(E.map(e=>(e.r.info&&e.r.info.iEval||'').trim()).filter(Boolean))]; const ev=evByName(ns[ns.length-1])||evByName(BRAND.bEval); return {ev,ns}; }
$('cmpEv').addEventListener('change',()=>{ CMP_EVSET=true; const ev=evById($('cmpEv').value); $('cmpCmd').checked=!ev||ev.cmd!==false; renderCompare(); });
$('cmpCmd').addEventListener('change',()=>{ CMP_EVSET=true; renderCompare(); });

// ---------- mapa corporal de pliegues y perímetros (figura + capa SVG; posiciones en pfk/assets/mapa_corporal.json) ----------
const BM={W:1000,H:520,FIG_H:490,TOP:15,COL:250,LINE:14.5};
BM.SLOT=(BM.W-2*BM.COL)/2; BM.BLOCK=3*BM.LINE+6;
const BM_STYLE={aumento:['#c2410c','▲'],disminucion:['#1c5cab','▼'],no_supera:['#6b6a65','='],no_disponible:['#6b6a65','○'],none:['#15202e','•']};
const bmSet=sex=>sex==='F'?'mujer':'hombre';
const bmFmt=(v,d,sign)=>{ if(v==null||!isF(v)) return '–'; if(Math.abs(v)<0.5*Math.pow(10,-d)){ v=0; sign=false; } return ((sign&&v>0?'+':'')+v.toFixed(d)).replace('.',',').replace('-','−'); };
// pliegues sobre la lámina de piel; perímetros sobre la lámina muscular
const bmStyle=tipo=>((window.ANTHROPOS_MAP||{}).style||{})[tipo]||(tipo==='pliegue'?'piel':'musculo');
function bmMarks(sex,side,tipo){ const P=(window.ANTHROPOS_MAP||{}).pos||{}, s=(P[bmStyle(tipo)]||{})[bmSet(sex)]||{}, sd=side==='izquierdo'?'izquierdo':'derecho', out={anterior:{},posterior:{}};
  ['anterior','posterior'].forEach(v=>{ const m=(s[v]||{})[sd]||{}; Object.keys(m).forEach(k=>{ if(A.SITES[k]&&A.SITES[k][0]===tipo) out[v][k]=m[k]; }); }); return out; }
function bmSpread(items,lo,hi){ items.sort((a,b)=>a[0]-b[0]); const B=BM.BLOCK; let prev=lo-B; const ys=items.map(([want])=>{ const y=Math.max(want-B/2,prev+B); prev=y; return y; });
  const over=ys.length? ys[ys.length-1]+B-hi : 0;
  if(over>0){ for(let i=0;i<ys.length;i++) ys[i]-=over; for(let i=ys.length-2;i>=0;i--) ys[i]=Math.min(ys[i],ys[i+1]-B);
    if(ys[0]<lo){ const st=(hi-lo-B)/Math.max(1,ys.length-1); for(let i=0;i<ys.length;i++) ys[i]=lo+i*st; } }
  return items.map((it,i)=>[ys[i],it[1]]); }
function bmMap(rows,sex,side,cmdOn,title){
  const MAP=window.ANTHROPOS_MAP; if(!MAP||!rows.length) return ''; const tipo=rows[0].tipo, sty=bmStyle(tipo), set=bmSet(sex), marks=bmMarks(sex,side,tipo), order=side==='izquierdo'?['posterior','anterior']:['anterior','posterior'];
  const slots={}, imgs=[], shapes=[], labels={0:[],1:[]}, W=BM.W, H=BM.H;
  order.forEach((v,i)=>{ const f=MAP.fig[sty+'_'+set+'_'+v], fw=BM.FIG_H*f.asp, x0=BM.COL+i*BM.SLOT+(BM.SLOT-fw)/2; slots[v]=[x0,BM.TOP,fw,BM.FIG_H,i];
    imgs.push(`<img src="${f.src}" alt="Vista ${v}" style="position:absolute;left:${(x0/W*100).toFixed(3)}%;top:${(BM.TOP/H*100).toFixed(3)}%;width:${(fw/W*100).toFixed(3)}%;height:${(BM.FIG_H/H*100).toFixed(3)}%">`); });
  rows.forEach(r=>{ const [tipo,view]=A.SITES[r.key], m=marks[view][r.key]; if(!m) return; const [x0,y0,fw,fh,col]=slots[view];
    const quiet=!bmShows(r,cmdOn), [color,sym]=quiet? ['#a3a29c',''] : BM_STYLE[cmdOn&&r.estado?r.estado:'none'], px=x=>x0+x*fw, py=y=>y0+y*fh; let ax, ay;
    if(m.x!=null){ ax=px(m.x); ay=py(m.y); shapes.push(`<circle cx="${ax.toFixed(1)}" cy="${ay.toFixed(1)}" r="${quiet?4.5:6.5}" fill="${color}" stroke="#fff" stroke-width="${quiet?1.6:2.2}"/>`); }
    else { const x1=px(m.x1), x2=px(m.x2), y=py(m.y), c=(m.c!=null?m.c:0.012)*fh, d=`M${x1.toFixed(1)},${y.toFixed(1)} Q${((x1+x2)/2).toFixed(1)},${(y+2*c).toFixed(1)} ${x2.toFixed(1)},${y.toFixed(1)}`;
      shapes.push(`<path d="${d}" fill="none" stroke="#fff" stroke-width="${quiet?4.5:6.5}" stroke-linecap="round"/><path d="${d}" fill="none" stroke="${color}" stroke-width="${quiet?2.2:3.6}" stroke-linecap="round"${cmdOn&&r.estado==='no_disponible'?' stroke-dasharray="5 4"':''}/>`);
      ax=col===0?x1:x2; ay=y; }
    if(!quiet) labels[col].push([ay,Object.assign({},r,{ax,ay,color,sym})]); });
  [0,1].forEach(col=>{ if(!labels[col].length) return; bmSpread(labels[col],4,H-4).forEach(([y,r])=>{ const right=col===1, tx=right?W-BM.COL+18:BM.COL-18, an=right?'start':'end', lx=right?W-BM.COL+12:BM.COL-12, ly=y+BM.LINE-4;
    shapes.push(`<polyline points="${r.ax.toFixed(1)},${r.ay.toFixed(1)} ${(lx+(right?-10:10)).toFixed(1)},${ly.toFixed(1)} ${lx.toFixed(1)},${ly.toFixed(1)}" fill="none" stroke="#8a8984" stroke-width="1"/>`);
    const u=r.unidad, l2=`${bmFmt(r.anterior,r.dec)} → ${bmFmt(r.actual,r.dec)} ${u}`, l3=`${bmFmt(r.delta,r.dec,true)} ${u}`+(cmdOn?` · ${r.corto}`:'');
    shapes.push(`<text x="${tx}" y="${(y+BM.LINE).toFixed(1)}" text-anchor="${an}" font-size="13" fill="#15202e"><tspan font-weight="700">${esc(r.nombre)}</tspan><tspan x="${tx}" dy="${BM.LINE}" font-size="12" fill="#3d4a5a">${esc(l2)}</tspan><tspan x="${tx}" dy="${BM.LINE}" font-size="12">${cmdOn?`<tspan fill="${r.color}" font-weight="700">${r.sym} </tspan>`:''}<tspan font-weight="700">${esc(l3)}</tspan></tspan></text>`); }); });
  return `<div class="bmap" style="position:relative;width:100%;height:0;padding-bottom:${(H/W*100).toFixed(3)}%;background:#fff">${imgs.join('')}<svg viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${esc(title||'')}" style="position:absolute;left:0;top:0;width:100%;height:100%;overflow:visible" font-family="IBM Plex Sans, Segoe UI, Helvetica, Arial, sans-serif">${shapes.join('')}</svg></div>`;
}
// ¿lleva valor en el mapa? con CMD95, solo los cambios que lo superan; sin CMD95, todos (igual que bodymap.shows_value)
const bmShows=(r,cmdOn)=>!cmdOn||r.estado==='aumento'||r.estado==='disminucion';
function bmLegend(cmdOn){ if(!cmdOn) return '<p class="note">CMD95 desactivado por el profesional: se muestran los valores y su diferencia, sin interpretarlos frente al error de medida.</p>';
  return '<p class="note" style="display:flex;gap:14px;flex-wrap:wrap">'+[['aumento','Aumento que supera el CMD95'],['disminucion','Disminución que supera el CMD95'],['no_supera','No supera el CMD95'],['no_disponible','CMD95 no disponible']].map(([s,t])=>`<span><b style="color:${BM_STYLE[s][0]}">${BM_STYLE[s][1]}</b> ${t}</span>`).join('')+'<span><b style="color:#a3a29c">●</b> En el mapa, en gris y sin valor: no supera el CMD95 o no hay CMD95 (detalle en la tabla)</span></p>'; }
function bmTable(rows,cmdOn,cls){ if(!rows.length) return ''; const n=cls==='n'?'n':'num', d0=rows[0].fechaAnterior, d1=rows[0].fechaActual, same=rows.every(r=>r.fechaAnterior===d0&&r.fechaActual===d1);
  return `<table class="${cls==='n'?'':'res bmt'}"><thead><tr><th>Sitio</th><th>Vista · lado</th><th class="${n}">Anterior${same?'<br><small>'+esc(fdate(d0))+'</small>':''}</th><th class="${n}">Actual${same?'<br><small>'+esc(fdate(d1))+'</small>':''}</th><th class="${n}">Cambio</th>${cmdOn?`<th class="${n}">CMD95</th><th>Interpretación</th>`:''}</tr></thead><tbody>`+
    rows.map(r=>{ const [c,s]=BM_STYLE[cmdOn&&r.estado?r.estado:'none']; return `<tr><td class="bmt-s">${esc(r.nombre)}</td><td data-l="Vista · lado"><span>${esc(r.vista)}</span></td><td class="${n}" data-l="Anterior"><span>${bmFmt(r.anterior,r.dec)}<span class="bmt-u"> ${esc(r.unidad)}</span></span></td><td class="${n}" data-l="Actual"><span>${bmFmt(r.actual,r.dec)}<span class="bmt-u"> ${esc(r.unidad)}</span></span></td><td class="${n}" data-l="Cambio"><b>${bmFmt(r.delta,r.dec,true)} ${esc(r.unidad)}</b></td>${cmdOn?`<td class="${n}" data-l="CMD95"><span>${r.cmd95!=null?'±'+bmFmt(r.cmd95,r.dec)+' '+esc(r.unidad):'–'}</span></td><td data-l="Interpretación"><span><b style="color:${c}">${s}</b> ${esc(r.texto)}</span></td>`:''}</tr>`; }).join('')+'</tbody></table>'; }
let CMP_MAPREF='prev';
function cmpMapRows(T){ const {p}=cmpProt(), side=(p&&p.side)||'derecho', keys=Object.keys(A.SITES).filter(k=>!p||!p.vars||p.vars.indexOf(k)>=0);
  return {side,rows:A.siteChanges(CMP.map(e=>({V:e.V,date:e.date})),T.tem,T.cmdOn,keys,CMP_MAPREF,side)}; }
function cmpMapHTML(T,cls){ const {side,rows}=cmpMapRows(T), sex=(CMP[CMP.length-1]||{}).sexo||''; let h='';
  [['pliegue','Pliegues cutáneos'],['perimetro','Perímetros']].forEach(([t,title])=>{ const rs=rows.filter(r=>r.tipo===t); if(!rs.length) return;
    const none=T.cmdOn&&!rs.some(r=>bmShows(r,true));
    h+=`<h3>${title}${none?' <span class="note" style="font-weight:400">· ningún sitio supera el CMD95</span>':''}</h3>${bmMap(rs,sex,side,T.cmdOn,'Mapa corporal · '+title)}<div class="${cls==='n'?'':'tablewrap'}">${bmTable(rs,T.cmdOn,cls)}</div>`; });
  return h? h+bmLegend(T.cmdOn) : ''; }
$('cmpMapRef').addEventListener('click',e=>{ const b=e.target.closest('[data-r]'); if(!b) return; CMP_MAPREF=b.dataset.r; [...$('cmpMapRef').children].forEach(x=>x.setAttribute('aria-pressed',x===b)); renderCompare(); });

// ---------- crecimiento: IMC para la edad (OMS 2007) en la comparación (igual que report.growth_rows) ----------
function growthRows(E){ return E.map(e=>{ const r={fecha:e.date,edad:e.edad,peso:e.V.peso,talla:e.V.talla,imc:null,z:null,percentil:null,categoria:'',nivel:'',referencia:'OMS 2007, IMC para la edad (5–19 años)',motivo:''};
  if(isF(e.V.peso)&&isF(e.V.talla)) r.imc=e.V.peso/Math.pow(e.V.talla/100,2);
  try{ const g=A.bmiForAge(e.V.peso,e.V.talla,e.sexo,e.edad); Object.assign(r,{z:g.z,percentil:g.percentil,categoria:g.categoria,nivel:g.nivel}); if(g.improbable) r.motivo='|z| > 5: valor biológicamente improbable'; }
  catch(err){ r.motivo=err&&err.message||String(err); }
  return r; }); }
function growthPts(G,E){ return G.map((r,i)=>({edad:r.edad,imc:r.z!=null?r.imc:null,label:fdate(r.fecha),col:E[i].col})); }
function growthTable(G,cls){ const n=cls==='n'?'n':'num';
  return `<thead><tr><th>Fecha</th><th class="${n}">Edad (años)</th><th class="${n}">Peso (kg)</th><th class="${n}">Talla (cm)</th><th class="${n}">IMC</th><th class="${n}">z</th><th class="${n}">Percentil</th><th>Categoría OMS</th><th>Referencia</th></tr></thead><tbody>`+
    G.map(r=>{ const [c,sy]=PF_STYLE[r.nivel]||PF_STYLE['']; const cat=r.categoria? `<b style="color:${c}">${sy}</b> ${esc(r.categoria)}${r.motivo?`<br><span class="chip warn">${esc(r.motivo)}</span>`:''}` : esc(r.motivo);
      return `<tr><td>${esc(fdate(r.fecha))}</td><td class="${n}">${fmt(r.edad,2)}</td><td class="${n}">${fmt(r.peso,1)}</td><td class="${n}">${fmt(r.talla,1)}</td><td class="${n}">${fmt(r.imc,1)}</td><td class="${n}"><b>${r.z!=null?sg(r.z,2):'–'}</b></td><td class="${n}">${r.percentil!=null?fmt(r.percentil,1):'–'}</td><td>${cat}</td><td style="font-size:11.5px">${esc(r.referencia)}</td></tr>`; }).join('')+'</tbody>'; }

// ---------- seguimiento con error de medida ----------
const RAMP_L=['#86b6ef','#6da7ec','#5598e7','#3987e5','#2a78d6','#256abf','#1c5cab','#184f95','#104281'];
const RAMP_D=['#1c5cab','#256abf','#2a78d6','#3987e5','#5598e7','#6da7ec','#86b6ef','#9ec5f4','#b7d3f6'];
const isDark=()=>{ const c=(C.bg||'#fff').replace('#',''); if(c.length<6) return false; const v=parseInt(c,16); return ((v>>16&255)*.299+(v>>8&255)*.587+(v&255)*.114)<128; };
function ramp(n){ const R0=isDark()?RAMP_D:RAMP_L; if(n<=1) return [R0[R0.length-2]]; return [...Array(n)].map((_,i)=>R0[Math.round(i*(R0.length-1)/(n-1))]); }
const MET=Object.fromEntries(A.METRICS.map(m=>[m.key,m]));
const CMP_DEFAULT=['s6','adip_pct','adip_kg','pct_yuhC','musc_kg','musc_pct','peso','imo','cin','ict','endo','meso','ecto'];
let CMPV=null, CMPU='kg', TRK=null, TRKKEY='', SNAP=false;
try{ CMPV=JSON.parse(localStorage.getItem('antro_cmpvars_v1')||'null'); }catch(e){ CMPV=null; }
function userTem(){ const u={};
  A.GROUPS.forEach(G=>{ const st=ETM[G.id]; if(!st||!st.data) return; G.vars.forEach((v,vi)=>{ const r=A.temGroup(st.data.map(s=>(s[vi]||[]).slice(0,st.k))); if(r&&r.n>=2&&isF(r.temPct)) u[v[0]]=r.temPct; }); });
  return u; }
function cmpErrSource(E){
  const g=cmpGuessEv(E);
  if(!CMP_EVSET){ $('cmpEv').value=g.ev?g.ev.id:''; $('cmpCmd').checked=!g.ev||g.ev.cmd!==false; }
  const ev=evById($('cmpEv').value), on=$('cmpCmd').checked, rel=ev&&on? relOf(ev) : null;
  $('cmpErrNote').textContent= g.ns.length>1? 'Atención: estas evaluaciones las hicieron distintos antropometristas ('+g.ns.join(', ')+'); el error entre evaluadores es mayor.' : '';
  return {ev,on,rel};
}
function trackingFor(E){
  const ut=userTem(), src=cmpErrSource(E), key=JSON.stringify([E.map(e=>e.r.id+(e.r.savedAt||'')),$('tol').value,$('oAdj').checked,ut,src.ev?src.ev.id:'',src.on,src.rel?src.rel.label:'']);
  if(key!==TRKKEY){ TRK=A.tracking(E.map(e=>({V:e.V,M:e.r.M||{},sexo:e.sexo,edad:e.edad})),{tol:$('tol').value,ajustar:$('oAdj').checked,userTem:ut,n:600,rel:src.rel,cmdOn:src.on}); TRKKEY=key; }
  return TRK;
}
const metOk=(T,k)=>T.values.filter(o=>isF(o[k])).length>=1;
const metOk2=(T,k)=>T.values.filter(o=>isF(o[k])).length>=2;
function deltaInfo(T,k){ const v=T.values.map(o=>o[k]).filter(isF); if(v.length<2) return null; const d=v[v.length-1]-v[0], mdc=T.mdc[k];
  return {d,dp:v[0]?d/v[0]*100:null,mdc,real:isF(mdc)&&Math.abs(d)>mdc}; }
const chipCh=(x)=>x&&isF(x.mdc)? (x.real? `<span class="chip ok">${x.d>0?'↑':'↓'} cambio real</span>` : '<span class="chip na">≈ dentro del error</span>') : '';
function cmpProt(){ const E=CMP, last=E[E.length-1]; const id=last&&last.r.info? last.r.info.iProt : '';
  const vars=[...new Set([].concat(...E.map(e=>measuredKeys(e.r.M))))];
  return {p:protById(id)||PROTO.infer(vars),vars,named:!!protById(id)}; }
function cmpSections(){ const {p,vars}=cmpProt(), sex=(CMP[CMP.length-1]||{}).sexo||'';
  const av=PROTO.sectionsFor(vars,sex,'cmp'), ch=p.sectionsCmp&&p.sectionsCmp.length? p.sectionsCmp : av; return av.filter(s=>ch.indexOf(s)>=0); }

function renderCompare(){
  CMP=cmpSeries(); const box=$('cmpBox');
  if(CMP.length<2){ box.hidden=true; $('cmpHint').hidden=false; return; } box.hidden=false; $('cmpHint').hidden=true;
  const E=CMP, n=E.length, T=trackingFor(E);
  $('cmpLeg').innerHTML=E.map(e=>`<span style="color:${e.col}">${esc(e.label)}</span>`).join('');
  $('cmpWarn').textContent= new Set(E.map(e=>normName(e.name))).size>1? 'Atención: comparas evaluaciones de distintas personas.' : '';
  const qc=[]; E.forEach(e=>{ (e.r.warn||[]).concat(A.validate(e.V,e.sexo,[])).filter((w,i,a)=>a.indexOf(w)===i&&!/^Falta el sexo/.test(w)||(/^Falta el sexo/.test(w)&&!e.sexo)).forEach(w=>qc.push(`<li><b>${esc(fdate(e.date))}</b>: ${esc(w)}</li>`)); });
  $('cmpQC').hidden=!qc.length; $('cmpQC').innerHTML=qc.length? '<b>Control de calidad de los datos</b><ul style="margin:4px 0 0 18px;padding:0">'+qc.join('')+'</ul>' : '';
  // KPIs
  const kcol={peso:C.muted,s6:C.adip,adip_kg:C.adip,pct_yuhC:C.adip,musc_kg:C.musc,imo:C.musc,cin:C.muted};
  $('cmpKpis').innerHTML=Object.keys(kcol).filter(k=>metOk2(T,k)).slice(0,6).map(k=>{ const m=MET[k], v=T.values.map(o=>o[k]).filter(isF), x=deltaInfo(T,k);
    return kpi(m.label+(m.unit?` (${m.unit})`:''),fmt(v[v.length-1],m.dec),`Δ ${sg(x.d,m.dec)}`+(T.cmdOn?` · ${x.real?'<span style="font-weight:700;color:var(--ink)">cambio real</span>':'dentro del error'}`:''),kcol[k]); }).join('');
  // tabla de cambios
  $('cmpKTable').innerHTML=`<thead><tr><th>Variable</th>${E.map(e=>`<th class="num" style="color:${e.col}">${esc(fdate(e.date))}</th>`).join('')}<th class="num">Δ total</th><th class="num">Δ %</th>${T.cmdOn?'<th class="num">CMD95</th><th>Interpretación</th>':''}</tr></thead><tbody>`+
    A.METRICS.filter(m=>metOk(T,m.key)).map(m=>{ const x=deltaInfo(T,m.key);
      return `<tr><td>${m.label}${m.unit?` <span class="note">(${m.unit})</span>`:''}</td>${T.values.map(o=>`<td class="num">${fmt(o[m.key],m.dec)}</td>`).join('')}<td class="num"><b>${x?sg(x.d,m.dec):'–'}</b></td><td class="num">${x&&x.dp!=null?sg(x.dp,1)+' %':'–'}</td>${T.cmdOn?`<td class="num" title="${esc((T.mdcSrc||{})[m.key]||'')}">${isF(T.mdc[m.key])?'±'+fmt(T.mdc[m.key],m.dec):'–'}</td><td>${chipCh(x)}</td>`:''}</tr>`; }).join('')+'</tbody>';
  $('cmpCmdNote').hidden=!T.cmdOn; $('cmpEtmBox').hidden=!T.cmdOn;
  { const mh=cmpSections().indexOf('mapa')>=0? cmpMapHTML(T) : ''; $('cmpMapBox').hidden=!mh; $('cmpMap').innerHTML=mh; }
  { const G=cmpSections().indexOf('crecimiento')>=0? growthRows(E) : [], on=G.some(r=>r.z!=null); $('cmpGrowthBox').hidden=!on;
    if(on){ $('cmpGrowthT').innerHTML=growthTable(G); growthE($('cmpGrowthE'),growthPts(G,E),E[E.length-1].sexo); } }
  // selector de variables de los paneles
  const avail=A.METRICS.filter(m=>metOk2(T,m.key)).map(m=>m.key);
  const sel=(CMPV||CMP_DEFAULT).filter(k=>avail.indexOf(k)>=0);
  $('cmpVars').innerHTML=avail.map(k=>`<button type="button" class="chipbtn" data-cv="${k}" aria-pressed="${sel.indexOf(k)>=0}">${esc(MET[k].label+(MET[k].unit?' ('+MET[k].unit+')':''))}</button>`).join('');
  $('cmpPanels').innerHTML=sel.map(k=>`<div class="smp"><div class="ech" id="pn_${k}" role="img" style="height:250px" aria-label="${esc(MET[k].label)}"></div><button class="btn sm smpng" data-png="pn_${k}">PNG</button></div>`).join('')||'<p class="note">Elige variables con «Elegir variables».</p>';
  sel.forEach(k=>PNGT['pn_'+k]=MET[k].label+(MET[k].unit?' ('+MET[k].unit+')':''));
  // somatotipo (tabla original)
  $('cmpSTable').innerHTML=`<thead><tr><th>Visita · fecha</th><th class="num">Somatotipo</th><th class="num">X</th><th class="num">Y</th><th class="num">SDD vs anterior</th><th class="num">SAD vs anterior</th></tr></thead><tbody>`+E.map((e,i)=>{ const p=E[i-1];
    return `<tr><td style="color:${e.col};font-weight:600">${i+1} · ${esc(e.label)}</td><td class="num">${e.S.ok?fmt(e.S.endo,1)+'–'+fmt(e.S.meso,1)+'–'+fmt(e.S.ecto,1):'–'}</td><td class="num">${e.S.ok?fmt(e.S.X,2):'–'}</td><td class="num">${e.S.ok?fmt(e.S.Y,2):'–'}</td><td class="num">${p&&p.S.ok&&e.S.ok?fmt(A.sdd(e.S,p.S),2):'–'}</td><td class="num">${p&&p.S.ok&&e.S.ok?fmt(A.sad(e.S,p.S),2):'–'}</td></tr>`; }).join('')+'</tbody>';
  const sOk=E.filter(e=>e.S.ok);
  $('cmpSNote').textContent= sOk.length>1? `Desplazamiento total (primera → última): SDD ${fmt(A.sdd(sOk[sOk.length-1].S,sOk[0].S),2)} · SAD ${fmt(A.sad(sOk[sOk.length-1].S,sOk[0].S),2)}. SDD ≥ 2 o SAD ≥ 1 indican somatotipos diferentes.` : '';
  const sec=cmpSections();
  $('cmpSomaBox').hidden=!(sOk.length&&sec.indexOf('soma')>=0); $('cmpPhBox').hidden=sec.indexOf('phantom')<0;
  if(!$('cmpPh').dataset.built){ $('cmpPh').innerHTML=PH_GROUPS.map(([g,t])=>`<figure><div class="panelhead"><h3>${t}</h3><button class="btn sm" data-png="cph_${g}">PNG</button></div><div class="ech" role="img" id="cph_${g}" aria-label="Comparación Phantom · ${t}"></div></figure>`).join(''); $('cmpPh').dataset.built='1'; PH_GROUPS.forEach(([g,t])=>PNGT['cph_'+g]='Comparación Phantom · '+t); }
  // ETM usado
  const used=ALLV.filter(k=>E.some(e=>isF(e.V[k])));
  $('cmpEtm').innerHTML='<thead><tr><th>Variable</th><th class="num">Error usado</th><th class="num">Tolerancia ISAK</th><th>Fuente</th><th></th></tr></thead><tbody>'+used.map(k=>{ const t=T.tem[k];
    return `<tr><td>${esc(A.VAR[k].name)}</td><td class="num">${fmt(t.pct,2)} %</td><td class="num">≤ ${fmt(t.tol,1)} %</td><td>${esc(t.src)}</td><td>${t.pct>t.tol?'<span class="chip warn">supera la tolerancia</span>':''}</td></tr>`; }).join('')
    +'<tr class="grp"><td colspan="5">CMD95 de las variables derivadas</td></tr>'+A.METRICS.filter(m=>isF(T.mdc[m.key])&&metOk(T,m.key)).map(m=>`<tr><td>${esc(m.label)}${m.unit?' ('+m.unit+')':''}</td><td class="num">±${fmt(T.mdc[m.key],m.dec)}</td><td></td><td>${esc((T.mdcSrc||{})[m.key]||'')}</td><td></td></tr>`).join('')+'</tbody>';
  drawCompare();
}
$('cmpVarsBtn').addEventListener('click',()=>{ $('cmpVars').hidden=!$('cmpVars').hidden; });
$('cmpVars').addEventListener('click',e=>{ const b=e.target.closest('[data-cv]'); if(!b) return; const T=trackingFor(CMP), avail=A.METRICS.filter(m=>metOk2(T,m.key)).map(m=>m.key);
  let sel=(CMPV||CMP_DEFAULT).filter(k=>avail.indexOf(k)>=0); const k=b.dataset.cv; sel= sel.indexOf(k)>=0? sel.filter(x=>x!==k) : avail.filter(x=>sel.indexOf(x)>=0||x===k);
  CMPV=sel; try{ localStorage.setItem('antro_cmpvars_v1',JSON.stringify(sel)); }catch(err){} renderCompare(); $('cmpVars').hidden=false; });
$('cmpUnit').addEventListener('click',e=>{ const b=e.target.closest('[data-u]'); if(!b) return; CMPU=b.dataset.u; [...$('cmpUnit').children].forEach(x=>x.setAttribute('aria-pressed',x===b)); cmpCompE($('cmpMass')); });

// panel pequeño de una variable: su escala, banda 1.ª evaluación ± CMD95, punto relleno si el cambio es real
function panelE(el,k){
  const T=TRK, m=MET[k], E=CMP, vals=T.values.map(o=>isF(o[k])?o[k]:null), mdc=isF(T.mdc[k])?T.mdc[k]:null;
  const valid=vals.filter(isF); if(valid.length<1) return echEmpty(el,'Sin datos');
  const base=valid[0]; let prev=null; const real=vals.map(v=>{ if(v==null) return false; const r=prev!=null&&mdc!=null&&Math.abs(v-prev)>mdc; prev=v; return r; });
  let lo=Math.min(...valid), hi=Math.max(...valid); if(mdc){ lo=Math.min(lo,base-mdc); hi=Math.max(hi,base+mdc); }
  const span=(hi-lo)||Math.abs(base)*0.05||1, x=deltaInfo(T,k);
  const sub= x? `Δ ${sg(x.d,m.dec)}`+(mdc? ` · ${x.real?'cambio real':'dentro del error'} (±${fmt(mdc,m.dec)})` : '') : '';
  const last=vals.map((v,i)=>v!=null?i:-1).filter(i=>i>=0).pop();
  const ch=ech(el,()=>panelE(el,k)); el.__draw=t=>panelE(t,k);
  ch.setOption({animation:!SNAP,
    title:{text:m.label+(m.unit?` (${m.unit})`:''),subtext:sub,left:'center',top:4,itemGap:4,textStyle:{color:C.ink,fontFamily:EF.sans,fontSize:13,fontWeight:600},subtextStyle:{color:x&&x.real?C.ink:C.muted,fontFamily:EF.sans,fontSize:11,fontWeight:x&&x.real?600:400}},
    grid:{left:6,right:16,top:58,bottom:4,containLabel:true},
    tooltip:echTip({trigger:'axis',axisPointer:{type:'line',lineStyle:{color:C.muted,type:[4,4]}},formatter:ps=>{ const i=ps[0].dataIndex, v=vals[i]; let p=null; for(let j=i-1;j>=0;j--) if(vals[j]!=null){ p=vals[j]; break; }
      return tBox(esc(fdate(E[i].date)),C.ink,[tRow(m.label,fmt(v,m.dec)+(m.unit?' '+m.unit:''))].concat(p!=null&&v!=null?[tRow('Δ vs anterior',sg(v-p,m.dec))]:[]).concat(mdc?[tRow('CMD95','±'+fmt(mdc,m.dec)),tRow('Cambio',real[i]?'real':'dentro del error',real[i]?C.ok:null)]:[])); }}),
    xAxis:{type:'category',boundaryGap:['8%','8%'],data:E.map(e=>fdate(e.date).replace(/-(\d\d)(\d\d)$/,'-$2')),axisLine:{lineStyle:{color:C.line}},axisTick:{show:false},axisLabel:{color:C.muted,fontFamily:EF.mono,fontSize:10,interval:0,hideOverlap:true}},
    yAxis:Object.assign(echAxis(),{type:'value',min:lo-span*0.22,max:hi+span*0.34,splitNumber:4,axisLabel:{showMinLabel:false,showMaxLabel:false,color:C.muted,fontFamily:EF.mono,fontSize:10,formatter:v=>fmt(v,m.dec>=2&&span<1?2:m.dec>1?1:m.dec===0?0:1)}}),
    series:[{type:'line',data:vals.map((v,i)=>({value:v,symbolSize:real[i]?11:8,itemStyle:{color:real[i]?C.c1:C.surface,borderColor:C.c1,borderWidth:2},
        label:{show:v!=null&&(i===0||i===last||real[i]),position:'top',distance:6,color:C.ink,fontFamily:EF.mono,fontSize:10.5,formatter:q=>fmt(q.value,m.dec)}})),
      connectNulls:true,symbol:'circle',lineStyle:{color:C.c1,width:2},z:3,
      markArea:mdc?{silent:true,itemStyle:{color:C.muted,opacity:0.14},data:[[{yAxis:base-mdc},{yAxis:base+mdc}]]}:undefined,
      markLine:mdc?{silent:true,symbol:'none',label:{show:false},lineStyle:{color:C.muted,type:[3,4],width:1},data:[{yAxis:base}]}:undefined}]},{notMerge:true});
}
// 5 masas de Kerr por evaluación: barras apiladas (kg o % del peso), con etiquetas
function cmpCompE(el){
  const E=CMP, KS=[['adip','Masa adiposa'],['musc','Masa muscular'],['osea','Masa ósea'],['resid','Masa residual'],['piel','Masa de piel']];
  if(!E.some(e=>e.K.ok)) return echEmpty(el,'Sin fraccionamiento de Kerr en estas evaluaciones');
  const pct=CMPU==='pct', ch=ech(el,()=>cmpCompE(el)); el.__draw=t=>cmpCompE(t);
  ch.setOption({animation:!SNAP,legend:{bottom:0,textStyle:{color:C.muted,fontFamily:EF.sans,fontSize:11.5},itemWidth:12,itemHeight:10},
    tooltip:echTip({trigger:'axis',axisPointer:{type:'shadow'},formatter:ps=>{ const e=E[ps[0].dataIndex]; return tBox(esc(fdate(e.date)),C.ink,e.K.ok?KS.map(([k,n])=>tRow(n,fmt(e.K.by[k].kg,2)+' kg · '+fmt(e.K.by[k].pctPeso,1)+' %',C[k])):[tRow('Sin datos','')]); }}),
    grid:{left:8,right:8,top:30,bottom:36,containLabel:true},
    xAxis:{type:'category',data:E.map(e=>fdate(e.date)),axisLine:{lineStyle:{color:C.line}},axisTick:{show:false},axisLabel:{color:C.muted,fontFamily:EF.mono,fontSize:10.5}},
    yAxis:Object.assign(echAxis(),{type:'value',name:pct?'% del peso':'kg',nameTextStyle:{color:C.muted,fontFamily:EF.mono}}),
    series:KS.map(([k,n])=>({type:'bar',name:n,stack:'m',barMaxWidth:70,data:E.map(e=>e.K.ok?(pct?e.K.by[k].pctPeso:e.K.by[k].kg):null),
      itemStyle:{color:C[k],borderColor:C.surface,borderWidth:1.5},label:{show:true,position:'inside',color:k==='adip'||k==='resid'?'#15202E':'#fff',fontFamily:EF.mono,fontSize:10.5,formatter:q=>q.value>=(pct?4:1.5)?fmt(q.value,1):''}}))},{notMerge:true});
}
// pliegue por pliegue: cada evaluación (rampa de antigua a reciente), rango y Δ primera → última con su CMD95
function cmpSkinE(el){
  const E=CMP, T=TRK, keys=PROTO.S8.filter(k=>E.some(e=>isF(e.V[k])));
  if(!keys.length) return echEmpty(el,'Sin pliegues en estas evaluaciones');
  const cols=ramp(E.length), names=keys.map(k=>A.VAR[k].name).reverse();
  const dtxt=keys.map(k=>{ const v=E.map(e=>e.V[k]).filter(isF); if(v.length<2) return ''; const a=v[0], b=v[v.length-1], mdc=A.Z95*Math.SQRT2*T.tem[k].pct/100*(a+b)/2, r=Math.abs(b-a)>mdc;
    return `{${r?'r':'n'}|Δ ${sg(b-a,1)}${r?' · real':' · ±'+fmt(mdc,1)}}`; }).reverse();
  const ch=ech(el,()=>cmpSkinE(el)); el.__draw=t=>cmpSkinE(t);
  ch.setOption({animation:!SNAP,legend:{top:0,textStyle:{color:C.muted,fontFamily:EF.sans,fontSize:11},itemWidth:10,itemHeight:10,data:E.map(e=>fdate(e.date))},
    tooltip:echTip({trigger:'item',formatter:p=>p.seriesType==='scatter'? tBox(esc(p.seriesName),C.ink,[tRow(p.value[1],fmt(p.value[0],1)+' mm')]) : ''}),
    grid:{left:8,right:8,top:40,bottom:4,containLabel:true},
    xAxis:Object.assign(echAxis(),{type:'value',name:'mm',min:0,nameTextStyle:{color:C.muted,fontFamily:EF.mono}}),
    yAxis:[{type:'category',data:names,axisLine:{show:false},axisTick:{show:false},axisLabel:{color:C.ink,fontFamily:EF.sans,fontSize:11.5}},
      {type:'category',data:names,position:'right',axisLine:{show:false},axisTick:{show:false},axisLabel:{fontFamily:EF.mono,fontSize:10.5,formatter:(v,i)=>dtxt[i]||'',rich:{r:{color:C.ink,fontWeight:600,fontFamily:EF.mono,fontSize:10.5},n:{color:C.muted,fontFamily:EF.mono,fontSize:10.5}}}}],
    series:keys.map(k=>{ const v=E.map(e=>e.V[k]).filter(isF); return {type:'line',silent:true,symbol:'none',lineStyle:{color:C.line,width:6},data:[[Math.min(...v),A.VAR[k].name],[Math.max(...v),A.VAR[k].name]]}; })
      .concat(E.map((e,i)=>({type:'scatter',name:fdate(e.date),symbolSize:12,itemStyle:{color:cols[i],borderColor:C.surface,borderWidth:1.5},data:keys.filter(k=>isF(e.V[k])).map(k=>[e.V[k],A.VAR[k].name])})))},{notMerge:true});
}
function drawCmpMass(c){ if(isEch(c)) cmpCompE(c); }
function drawCompare(){ if(CMP.length<2||!TRK) return;
  [...$('cmpPanels').querySelectorAll('.ech')].forEach(el=>panelE(el,el.id.slice(3)));
  cmpCompE($('cmpMass')); cmpSkinE($('cmpSkin'));
  if(!$('cmpSomaBox').hidden){ const P=cmpSomaPts(); drawSomaCore($('cmpSoma'),P,{mode:'path',legend:cmpSomaLegend(P),zoom:CMP_SZ,empty:'Sin somatotipo en estas evaluaciones'}); }
  if(!$('cmpPhBox').hidden) PH_GROUPS.forEach(([g])=>drawProfileMulti($('cph_'+g),cmpPhSeries(g))); }
PNGT.cmpMass='Composición en 5 componentes'; PNGT.cmpSoma='Somatocarta · evolución'; PNGT.cmpSkin='Pliegues cutáneos por sitio';

// imagen PNG (tema claro) de un gráfico ECharts dibujándolo en un contenedor fuera de pantalla
function echSnap(drawFn,w,h){
  const d=document.createElement('div'); d.style.cssText=`position:fixed;left:-10000px;top:0;width:${w}px;height:${h}px`; document.body.appendChild(d);
  SNAP=true; let u=''; try{ drawFn(d); const ch=echarts.getInstanceByDom(d); if(ch){ u=ch.getDataURL({type:'png',pixelRatio:2,backgroundColor:'#ffffff'}); if(ECH_RO) ECH_RO.unobserve(d); ch.dispose(); } } finally { SNAP=false; d.remove(); }
  return u;
}
function withLight(fn){ const root=document.documentElement, prv=root.getAttribute('data-theme'); root.setAttribute('data-theme','light'); readColors();
  try{ return fn(); } finally { if(prv==null) root.removeAttribute('data-theme'); else root.setAttribute('data-theme',prv); readColors(); } }
function pngEch(id,title){
  const el=$(id), w=Math.max(520,el.clientWidth), h=Math.max(240,el.clientHeight);
  const u=withLight(()=>echSnap(el.__draw,w,h)); draw();
  const im=new Image(); im.onload=()=>{ const pad=54, head=110, foot=60, o=document.createElement('canvas'); o.width=im.width+2*pad; o.height=im.height+head+foot; const g=o.getContext('2d');
    g.fillStyle='#FFFFFF'; g.fillRect(0,0,o.width,o.height); g.fillStyle='#15202E'; g.textBaseline='top'; g.font='600 45px "IBM Plex Sans", sans-serif'; g.fillText(title,pad,36);
    g.drawImage(im,pad,head); g.fillStyle='#556273'; g.font='30px "IBM Plex Sans", sans-serif'; g.fillText(($('iNombre').value||(CMP[0]&&CMP[0].name)||'')+' · Anthropos',pad,im.height+head+16);
    o.toBlob(b=>{ if(b) saveFile(id+'_'+slug($('iNombre').value||(CMP[0]&&CMP[0].name))+'.png',b); },'image/png'); };
  im.src=u;
}

// informe de seguimiento (PDF / vista previa), con las secciones del protocolo
function buildCmpReport(){
  if(CMP.length<2) return null;
  const E=CMP, T=trackingFor(E), n=E.length, sec=cmpSections(), {p:prot,named}=cmpProt();
  const panels=((CMPV||CMP_DEFAULT).filter(k=>metOk2(T,k)));
  const img=withLight(()=>{ const o={};
    o.pn=sec.indexOf('paneles')>=0? panels.map(k=>({k,u:echSnap(d=>panelE(d,k),360,230)})) : [];
    o.comp=sec.indexOf('kerr')>=0&&E.some(e=>e.K.ok)? echSnap(d=>{ const k=CMPU; CMPU='kg'; cmpCompE(d); CMPU=k; },700,300) : '';
    o.skin=sec.indexOf('pliegues')>=0&&PROTO.S8.some(k=>E.some(e=>isF(e.V[k])))? echSnap(d=>cmpSkinE(d),700,330) : '';
    o.somaZ=sec.indexOf('soma')>=0&&E.filter(e=>e.S.ok).length>1? echSnap(d=>somaE(d,cmpSomaPts(),{mode:'path',zoom:true}),360,420) : '';
    EXPORT_SCALE=2;
    const off=(wpx,hpx,fn)=>{ const c=document.createElement('canvas'); c.style.cssText=`position:fixed;left:-9999px;top:0;width:${wpx}px;height:${hpx}px`; document.body.appendChild(c); fn(c); const u=c.toDataURL('image/png'); c.remove(); return u; };
    o.soma=sec.indexOf('soma')>=0&&E.some(e=>e.S.ok)? off(540,470,c=>drawSomaCore(c,cmpSomaPts(),{mode:'path'})) : '';
    o.ph=sec.indexOf('phantom')>=0? PH_GROUPS.map(([g,t])=>{ const sr=cmpPhSeries(g); const nk=Math.max(...sr.map(s=>s.rows.length)); return nk? {t,img:off(340,40+nk*19,c=>drawProfileMulti(c,sr,true))} : null; }).filter(Boolean) : [];
    EXPORT_SCALE=0; o.C=Object.assign({},C); return o; });
  drawCompare();
  const names=[...new Set(E.map(e=>e.name))];
  const head=rHead('Informe de seguimiento',names.join(', ')), FOOT='\u0000FOOT\u0000';
  const leg=`<div style="display:flex;gap:14px;flex-wrap:wrap;font-size:11px;margin:4px 0">${E.map(e=>`<span style="display:inline-flex;align-items:center;gap:5px"><i style="display:inline-block;width:10px;height:10px;border-radius:50%;background:${e.col}"></i>${esc(e.label)}</span>`).join('')}</div>`;
  const chipR=x=>x&&isF(x.mdc)? (x.real?`<span class="ok">${x.d>0?'↑':'↓'} cambio real</span>`:'<span class="na">≈ dentro del error</span>') : '';
  const pages=[];
  const tblRows=A.METRICS.filter(m=>metOk(T,m.key));
  const kp=(lab,val,sub,col)=>`<div class="kpi" style="--c:${col}"><span>${lab}</span><b>${val}</b><i>${sub}</i></div>`;
  const kps=['peso','s6','adip_kg','pct_yuhC','musc_kg','imo','cin'].filter(k=>metOk2(T,k)).slice(0,4).map(k=>{ const m=MET[k], v=T.values.map(o=>o[k]).filter(isF), x=deltaInfo(T,k); return kp(m.label+(m.unit?' ('+m.unit+')':''),fmt(v[v.length-1],m.dec),`Δ ${sg(x.d,m.dec)}`+(T.cmdOn?` · ${x.real?'cambio real':'dentro del error'}`:''),'#0E7C86'); }).join('');
  if(sec.indexOf('resumen')>=0||true) pages.push(`<section class="rp">${head}<h1>Informe de seguimiento cineantropométrico</h1>
    <div class="info"><div><span>Evaluado</span><b>${esc(names.join(', '))}</b></div><div><span>Evaluaciones</span><b>${n}</b></div><div><span>Primera</span><b>${fdate(E[0].date)}</b></div><div><span>Última</span><b>${fdate(E[n-1].date)}</b></div>${named?`<div><span>Protocolo</span><b>${esc(prot.name)}</b></div>`:''}</div>
    ${kps?`<div class="kpis">${kps}</div>`:''}${leg}
    ${sec.indexOf('resumen')>=0?`<h2>Resumen de cambios</h2><table><thead><tr><th>Variable</th>${E.map(e=>`<th class="n">${esc(fdate(e.date))}</th>`).join('')}<th class="n">Δ total</th>${T.cmdOn?'<th class="n">CMD95</th><th>Interpretación</th>':''}</tr></thead><tbody>${tblRows.map(m=>{ const x=deltaInfo(T,m.key);
      return `<tr><td>${m.label}${m.unit?' ('+m.unit+')':''}</td>${T.values.map(o=>`<td class="n">${fmt(o[m.key],m.dec)}</td>`).join('')}<td class="n"><b>${x?sg(x.d,m.dec):'–'}</b></td>${T.cmdOn?`<td class="n">${isF(T.mdc[m.key])?'±'+fmt(T.mdc[m.key],m.dec):'–'}</td><td>${chipR(x)}</td>`:''}</tr>`; }).join('')}</tbody></table>
    <p class="note">${T.cmdOn?'Δ total: última menos primera evaluación. CMD95: cambio mínimo detectable al 95 % (1,96 · √2 · error de medida del evaluador). Un cambio mayor que el CMD95 se interpreta como real; uno menor no se distingue del error de medida.'+(T.relLabel?' Fuente: '+esc(T.relLabel)+'.':' Sin estudio test-retest: ETM de las réplicas o tolerancia ISAK, propagado por Monte Carlo.'):'Δ total: última menos primera evaluación. El evaluador desactivó el cambio mínimo detectable: las diferencias se muestran sin interpretar frente al error de medida.'}</p>`:''}${FOOT}</section>`);
  if(sec.indexOf('crecimiento')>=0){ const G=growthRows(E); if(G.some(r=>r.z!=null)){ const gi=withLight(()=>echSnap(d=>growthE(d,growthPts(G,E),E[n-1].sexo),700,380));
    pages.push(`<section class="rp">${head}<h2>Crecimiento: IMC para la edad (OMS 2007)</h2><p class="note">Líneas oficiales de la OMS (mediana, ±1, ±2 y ±3 DE) para el sexo del evaluado, sin extrapolar fuera de 5–19 años. Puntaje z con el método LMS (restringido más allá de ±3 DE). Categoría OMS: &gt; +2 obesidad, &gt; +1 sobrepeso, &lt; −2 delgadez, &lt; −3 delgadez severa; la categoría MINSAL queda pendiente porque usa el estadio de Tanner.</p><img src="${gi}" alt="IMC para la edad" style="width:100%"><table class="grt">${growthTable(G,'n')}</table>${FOOT}</section>`); } }
  if(sec.indexOf('mapa')>=0){ const {side,rows}=cmpMapRows(T), sex=(E[n-1]||{}).sexo||'';
    [['pliegue','Pliegues cutáneos'],['perimetro','Perímetros']].forEach(([t,title])=>{ const rs=rows.filter(r=>r.tipo===t); if(!rs.length) return;
      pages.push(`<section class="rp">${head}<h2>Mapa corporal · ${title}</h2><p class="note">Valor de ${CMP_MAPREF==='prev'?'la evaluación anterior':'la primera evaluación'} → valor actual y cambio con signo, en el lado ${esc(side)} del evaluado (${t==='pliegue'?'puntos':'arcos'}).${T.cmdOn?' El estado frente al CMD95 se indica con símbolo y texto, además del color.':''}</p>${bmMap(rs,sex,side,T.cmdOn,'Mapa corporal · '+title)}${bmTable(rs,T.cmdOn,'n')}${bmLegend(T.cmdOn)}${FOOT}</section>`); }); }
  for(let i=0;i<img.pn.length;i+=10) pages.push(`<section class="rp">${head}<h2>Seguimiento por variable${i?' (continuación)':''}</h2>
    <p class="note">Cada panel tiene su propia escala.${T.cmdOn?' Banda gris: 1.ª evaluación ± CMD95. Punto relleno: el cambio respecto de la evaluación anterior supera el CMD95.':''}</p>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:4px 10px">${img.pn.slice(i,i+10).map(x=>`<img src="${x.u}" alt="${esc(MET[x.k].label)}" style="width:100%">`).join('')}</div>${FOOT}</section>`);
  if(img.comp||img.skin) pages.push(`<section class="rp">${head}${img.comp?`<h2>Composición corporal en 5 componentes (Kerr, 1988)</h2><img src="${img.comp}" alt="Composición en 5 componentes">`:''}
    ${img.skin?`<h2>Pliegues cutáneos, sitio por sitio</h2><img src="${img.skin}" alt="Pliegues por sitio"><p class="note">A la derecha: Δ primera → última evaluación y su CMD95 («real» si lo supera).</p>`:''}${FOOT}</section>`);
  if(img.soma){ const st=$('cmpSTable').outerHTML.replace(/class="num"/g,'class="n"').replace(/ id="cmpSTable"/,'');
    const sl=`<div style="display:flex;gap:14px;flex-wrap:wrap;justify-content:center;font-size:11px;margin:2px 0 8px">${cmpSomaPts().map(p=>`<span style="display:inline-flex;align-items:center;gap:5px"><i style="display:inline-flex;align-items:center;justify-content:center;width:16px;height:16px;border-radius:50%;background:${p.col};color:#fff;font-style:normal;font-weight:700;font-size:9.5px">${p.num}</i>${esc(p.tipName.replace(/^\d+ · /,''))}</span>`).join('')}</div>`;
    pages.push(`<section class="rp">${head}<h2>Somatotipo: evolución en la somatocarta</h2><div style="display:flex;justify-content:center;gap:10px;align-items:flex-start"><img src="${img.soma}" alt="Somatocarta" style="width:${img.somaZ?380:540}px">${img.somaZ?`<figure style="margin:0"><img src="${img.somaZ}" alt="Detalle de la trayectoria" style="width:300px"><figcaption class="note" style="text-align:center">Detalle de la trayectoria</figcaption></figure>`:''}</div>${sl}${st}<p class="note">${esc($('cmpSNote').textContent)}</p>${FOOT}</section>`); }
  if(img.ph.length) pages.push(`<section class="rp">${head}<h2>Proporcionalidad Phantom: comparación de perfiles</h2>${leg}<p class="note">Puntajes z respecto del Phantom (170,18 cm); franja gris ±1.</p><div class="phg">${img.ph.map(p=>`<figure><h3>${p.t}</h3><img src="${p.img}" alt="${p.t}"></figure>`).join('')}</div>${FOOT}</section>`);
  const notes=$('cmpNotes').value.replace(/\s+$/,''), lines=$('cmpBoxLines').checked;
  const used=ALLV.filter(k=>E.some(e=>isF(e.V[k])));
  pages.push(`<section class="rp">${head}${sec.indexOf('etm')>=0&&T.cmdOn?`<h2>Error de medida usado</h2><p class="note">El error de cada variable se toma, en este orden: del error típico (Hopkins, 2000) del estudio test-retest del evaluador; de un ETM manual; de las réplicas M1–M3 de estas evaluaciones; de un valor por defecto (masa, estatura) o de la tolerancia ISAK. Si el estudio incluye una variable derivada, su CMD95 sale directo de su error típico; si no, se propaga por Monte Carlo.${T.relLabel?' Estudio: '+esc(T.relLabel)+'.':''}</p>
    <table><thead><tr><th>Variable</th><th class="n">ETM</th><th class="n">Tolerancia</th><th>Fuente</th></tr></thead><tbody>${used.map(k=>{ const t=T.tem[k]; return `<tr><td>${esc(A.VAR[k].name)}</td><td class="n">${fmt(t.pct,2)} %</td><td class="n">≤ ${fmt(t.tol,1)} %</td><td>${esc(t.src)}</td></tr>`; }).join('')}</tbody></table>`:''}
    <h2>Comentarios del evaluador</h2><div class="cmt">${notes?`<div class="txt">${esc(notes)}</div>`:''}${lines?'<div class="ln"></div>'.repeat(10):''}</div>${FOOT}</section>`);
  const NP=pages.length;
  return `<style>${REPORT_CSS}</style>`+pages.map((p,i)=>p.replace(FOOT,rFoot('Resultados recalculados con las mismas fórmulas para todas las evaluaciones.',i+1,NP))).join('');
}
$('cmpPdf').addEventListener('click',async()=>{ const html=buildCmpReport(); if(!html){ dbMsg('Selecciona al menos 2 evaluaciones.',true); return; } dbMsg('Generando el PDF de seguimiento…');
  try{ await htmlToPdf(html,`seguimiento_${slug(CMP[0].name)}_${CMP[0].date}_a_${CMP[CMP.length-1].date}.pdf`); dbMsg('PDF de seguimiento listo.'); }catch(e){ dbMsg('No se pudo generar el PDF ('+(e&&e.message||e)+').',true); } });
$('cmpPrev').addEventListener('click',()=>{ const html=buildCmpReport(); if(!html) return; const pv=$('cmpPreview'); pv.innerHTML=html; pv.hidden=false; });
$('cmpCsv').addEventListener('click',()=>{ if(CMP.length<2) return; const T=trackingFor(CMP), q=v=>`"${String(v==null?'':v).replace(/"/g,'""')}"`;
  const rows=[['Variable','Unidad'].concat(CMP.map(e=>e.date),['Delta total','CMD95','Cambio real'])].concat(A.METRICS.filter(m=>metOk(T,m.key)).map(m=>{ const x=deltaInfo(T,m.key);
    return [m.label,m.unit].concat(T.values.map(o=>isF(o[m.key])?o[m.key].toFixed(4):''),[x?x.d.toFixed(4):'',isF(T.mdc[m.key])?T.mdc[m.key].toFixed(4):'',x&&isF(x.mdc)?(x.real?'sí':'no'):'']); }));
  saveFile(`seguimiento_${slug(CMP[0].name)}.csv`,new Blob(['﻿'+rows.map(r=>r.map(q).join(';')).join('\r\n')],{type:'text/csv'})); });

// ---------- arranque ----------
$('fVer').textContent=APP_VERSION; $('fCite').textContent=HOWTOCITE; loadBrand(); brandDefaults(); loadETM(); loadEvs(); renderEvs(); renderRsVars(); $('rsFecha').value=new Date().toISOString().slice(0,10); buildMeasureTable(); loadProts(); renderComps(); renderETM(); readColors(); compute(); renderDB(); curTag();
$('oAdj').addEventListener('change',renderDB);
if(window.matchMedia){ const mq=window.matchMedia('(prefers-color-scheme: dark)'); const u=()=>{readColors();draw();}; mq.addEventListener?mq.addEventListener('change',u):mq.addListener(u); }
window.addEventListener('resize',()=>draw());
if(document.fonts&&document.fonts.ready) document.fonts.ready.then(()=>draw());
window.__A={get PROT(){return PROT}, get TRK(){return TRK}, buildCmpReport:()=>buildCmpReport(), setProt:id=>setProt(protById(id)), get CMP(){return CMP}, dbAll:()=>dbAll(),get ETM(){return ETM}, get EVS(){return EVS}, set EVS(v){EVS=v; saveEvs(); renderEvs();}, relReport:(ev,s)=>buildRelReport(ev,s), trColumns:(k,d,r)=>trColumns(k,d,r), trLabel:c=>trLabel(c), rsFromRows:r=>rsFromRows(r), get RS(){return RS}, TR_MARK, get R(){return R}, loadFile, compute, get M(){return M}, set M(v){M=v}, fill:fillMeasureInputs, report:()=>buildReport(), ngParseRows:r=>ngParseRows(r), ngExport:()=>ngExport(), ngCompare:g=>ngCompare(g), get NG(){return ngLoad()}};
})();

