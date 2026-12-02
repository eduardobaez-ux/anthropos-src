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
  PROT=JSON.parse(JSON.stringify(p)); PROT.sectionsInd=PROT.sectionsInd||[]; PROT.sectionsCmp=PROT.sectionsCmp||[]; PROT.reps=PROT.reps||2; PDIRTY=false;
  $('iProt').value=p.id; if(store.ok) try{ localStorage.setItem(PCUR,p.id); }catch(e){}
  renderProt(); applyMeasureFilter(); if(!silent) compute(); }
// al cargar una evaluación: su protocolo, o el integrado más pequeño que cubre lo medido
function protFromEval(){ const p=protById($('iProt').value)||PROTO.infer(measuredKeys()); setProt(p,true); }
const sexNow=()=>$('iSexo').value||'';
function secInd(){ return PROTO.reportSections(PROT,sexNow(),'ind'); }
function renderProt(){
  if(!PROT) return;
  const vs=PROT.vars, sex=sexNow();
  $('pSel').innerHTML=protList().map(p=>`<option value="${esc(p.id)}">${esc(p.name)}${p.builtin?'':' · propio'}</option>`).join('');
  $('pSel').value=PROT.id; $('pReps').value=String(PROT.reps);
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
function trackingFor(E){
  const ut=userTem(), key=JSON.stringify([E.map(e=>e.r.id+(e.r.savedAt||'')),$('tol').value,$('oAdj').checked,ut]);
  if(key!==TRKKEY){ TRK=A.tracking(E.map(e=>({V:e.V,M:e.r.M||{},sexo:e.sexo,edad:e.edad})),{tol:$('tol').value,ajustar:$('oAdj').checked,userTem:ut,n:600}); TRKKEY=key; }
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
    return kpi(m.label+(m.unit?` (${m.unit})`:''),fmt(v[v.length-1],m.dec),`Δ ${sg(x.d,m.dec)} · ${x.real?'<b>cambio real</b>':'dentro del error'}`,kcol[k]); }).join('');
  // tabla de cambios
  $('cmpKTable').innerHTML=`<thead><tr><th>Variable</th>${E.map(e=>`<th class="num" style="color:${e.col}">${esc(fdate(e.date))}</th>`).join('')}<th class="num">Δ total</th><th class="num">Δ %</th><th class="num">CMD95</th><th>Interpretación</th></tr></thead><tbody>`+
    A.METRICS.filter(m=>metOk(T,m.key)).map(m=>{ const x=deltaInfo(T,m.key);
      return `<tr><td>${m.label}${m.unit?` <span class="note">(${m.unit})</span>`:''}</td>${T.values.map(o=>`<td class="num">${fmt(o[m.key],m.dec)}</td>`).join('')}<td class="num"><b>${x?sg(x.d,m.dec):'–'}</b></td><td class="num">${x&&x.dp!=null?sg(x.dp,1)+' %':'–'}</td><td class="num">${isF(T.mdc[m.key])?'±'+fmt(T.mdc[m.key],m.dec):'–'}</td><td>${chipCh(x)}</td></tr>`; }).join('')+'</tbody>';
  // selector de variables de los paneles
  const avail=A.METRICS.filter(m=>metOk2(T,m.key)).map(m=>m.key);
  const sel=(CMPV||CMP_DEFAULT).filter(k=>avail.indexOf(k)>=0);
  $('cmpVars').innerHTML=avail.map(k=>`<button type="button" class="chipbtn" data-cv="${k}" aria-pressed="${sel.indexOf(k)>=0}">${esc(MET[k].label+(MET[k].unit?' ('+MET[k].unit+')':''))}</button>`).join('');
  $('cmpPanels').innerHTML=sel.map(k=>`<div class="smp"><div class="ech" id="pn_${k}" role="img" style="height:250px" aria-label="${esc(MET[k].label)}"></div><button class="btn sm smpng" data-png="pn_${k}">PNG</button></div>`).join('')||'<p class="note">Elige variables con «Elegir variables».</p>';
  sel.forEach(k=>PNGT['pn_'+k]=MET[k].label+(MET[k].unit?' ('+MET[k].unit+')':''));
  // somatotipo (tabla original)
  $('cmpSTable').innerHTML=`<thead><tr><th>Evaluación</th><th class="num">Somatotipo</th><th class="num">X</th><th class="num">Y</th><th class="num">SDD vs anterior</th><th class="num">SAD vs anterior</th></tr></thead><tbody>`+E.map((e,i)=>{ const p=E[i-1];
    return `<tr><td style="color:${e.col};font-weight:600">${esc(e.label)}</td><td class="num">${e.S.ok?fmt(e.S.endo,1)+'–'+fmt(e.S.meso,1)+'–'+fmt(e.S.ecto,1):'–'}</td><td class="num">${e.S.ok?fmt(e.S.X,2):'–'}</td><td class="num">${e.S.ok?fmt(e.S.Y,2):'–'}</td><td class="num">${p&&p.S.ok&&e.S.ok?fmt(A.sdd(e.S,p.S),2):'–'}</td><td class="num">${p&&p.S.ok&&e.S.ok?fmt(A.sad(e.S,p.S),2):'–'}</td></tr>`; }).join('')+'</tbody>';
  const sOk=E.filter(e=>e.S.ok);
  $('cmpSNote').textContent= sOk.length>1? `Desplazamiento total (primera → última): SDD ${fmt(A.sdd(sOk[sOk.length-1].S,sOk[0].S),2)} · SAD ${fmt(A.sad(sOk[sOk.length-1].S,sOk[0].S),2)}. SDD ≥ 2 o SAD ≥ 1 indican somatotipos diferentes.` : '';
  const sec=cmpSections();
  $('cmpSomaBox').hidden=!(sOk.length&&sec.indexOf('soma')>=0); $('cmpPhBox').hidden=sec.indexOf('phantom')<0;
  if(!$('cmpPh').dataset.built){ $('cmpPh').innerHTML=PH_GROUPS.map(([g,t])=>`<figure><div class="panelhead"><h3>${t}</h3><button class="btn sm" data-png="cph_${g}">PNG</button></div><div class="ech" role="img" id="cph_${g}" aria-label="Comparación Phantom · ${t}"></div></figure>`).join(''); $('cmpPh').dataset.built='1'; PH_GROUPS.forEach(([g,t])=>PNGT['cph_'+g]='Comparación Phantom · '+t); }
  // ETM usado
  const used=ALLV.filter(k=>E.some(e=>isF(e.V[k])));
  $('cmpEtm').innerHTML='<thead><tr><th>Variable</th><th class="num">ETM usado</th><th class="num">Tolerancia ISAK</th><th>Fuente</th><th></th></tr></thead><tbody>'+used.map(k=>{ const t=T.tem[k];
    return `<tr><td>${esc(A.VAR[k].name)}</td><td class="num">${fmt(t.pct,2)} %</td><td class="num">≤ ${fmt(t.tol,1)} %</td><td>${esc(t.src)}</td><td>${t.pct>t.tol?'<span class="chip warn">supera la tolerancia</span>':''}</td></tr>`; }).join('')+'</tbody>';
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
    yAxis:Object.assign(echAxis(),{type:'value',min:lo-span*0.22,max:hi+span*0.34,splitNumber:4,axisLabel:{color:C.muted,fontFamily:EF.mono,fontSize:10,formatter:v=>fmt(v,m.dec>=2&&span<1?2:m.dec>1?1:m.dec===0?0:1)}}),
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
  ch.setOption({animation:!SNAP,legend:{top:0,textStyle:{color:C.muted,fontFamily:EF.sans,fontSize:11.5},itemWidth:12,itemHeight:10},
    tooltip:echTip({trigger:'axis',axisPointer:{type:'shadow'},formatter:ps=>{ const e=E[ps[0].dataIndex]; return tBox(esc(fdate(e.date)),C.ink,e.K.ok?KS.map(([k,n])=>tRow(n,fmt(e.K.by[k].kg,2)+' kg · '+fmt(e.K.by[k].pctPeso,1)+' %',C[k])):[tRow('Sin datos','')]); }}),
    grid:{left:8,right:8,top:56,bottom:4,containLabel:true},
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
  if(!$('cmpSomaBox').hidden) drawSomaCore($('cmpSoma'),cmpSomaPts(),{mode:'path',empty:'Sin somatotipo en estas evaluaciones'});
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
  const kps=['peso','s6','adip_kg','pct_yuhC','musc_kg','imo','cin'].filter(k=>metOk2(T,k)).slice(0,4).map(k=>{ const m=MET[k], v=T.values.map(o=>o[k]).filter(isF), x=deltaInfo(T,k); return kp(m.label+(m.unit?' ('+m.unit+')':''),fmt(v[v.length-1],m.dec),`Δ ${sg(x.d,m.dec)} · ${x.real?'cambio real':'dentro del error'}`,'#0E7C86'); }).join('');
  if(sec.indexOf('resumen')>=0||true) pages.push(`<section class="rp">${head}<h1>Informe de seguimiento cineantropométrico</h1>
    <div class="info"><div><span>Evaluado</span><b>${esc(names.join(', '))}</b></div><div><span>Evaluaciones</span><b>${n}</b></div><div><span>Primera</span><b>${fdate(E[0].date)}</b></div><div><span>Última</span><b>${fdate(E[n-1].date)}</b></div>${named?`<div><span>Protocolo</span><b>${esc(prot.name)}</b></div>`:''}</div>
    ${kps?`<div class="kpis">${kps}</div>`:''}${leg}
    ${sec.indexOf('resumen')>=0?`<h2>Resumen de cambios</h2><table><thead><tr><th>Variable</th>${E.map(e=>`<th class="n">${esc(fdate(e.date))}</th>`).join('')}<th class="n">Δ total</th><th class="n">CMD95</th><th>Interpretación</th></tr></thead><tbody>${tblRows.map(m=>{ const x=deltaInfo(T,m.key);
      return `<tr><td>${m.label}${m.unit?' ('+m.unit+')':''}</td>${T.values.map(o=>`<td class="n">${fmt(o[m.key],m.dec)}</td>`).join('')}<td class="n"><b>${x?sg(x.d,m.dec):'–'}</b></td><td class="n">${isF(T.mdc[m.key])?'±'+fmt(T.mdc[m.key],m.dec):'–'}</td><td>${chipR(x)}</td></tr>`; }).join('')}</tbody></table>
    <p class="note">Δ total: última menos primera evaluación. CMD95: cambio mínimo detectable al 95 % (1,96 · √2 · ETM propagado por Monte Carlo). Un cambio mayor que el CMD95 se interpreta como real; uno menor no se distingue del error de medida.</p>`:''}${FOOT}</section>`);
  for(let i=0;i<img.pn.length;i+=10) pages.push(`<section class="rp">${head}<h2>Seguimiento por variable${i?' (continuación)':''}</h2>
    <p class="note">Cada panel tiene su propia escala. Banda gris: 1.ª evaluación ± CMD95. Punto relleno: el cambio respecto de la evaluación anterior supera el CMD95.</p>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:4px 10px">${img.pn.slice(i,i+10).map(x=>`<img src="${x.u}" alt="${esc(MET[x.k].label)}" style="width:100%">`).join('')}</div>${FOOT}</section>`);
  if(img.comp||img.skin) pages.push(`<section class="rp">${head}${img.comp?`<h2>Composición corporal en 5 componentes (Kerr, 1988)</h2><img src="${img.comp}" alt="Composición en 5 componentes">`:''}
    ${img.skin?`<h2>Pliegues cutáneos, sitio por sitio</h2><img src="${img.skin}" alt="Pliegues por sitio"><p class="note">A la derecha: Δ primera → última evaluación y su CMD95 («real» si lo supera).</p>`:''}${FOOT}</section>`);
  if(img.soma){ const st=$('cmpSTable').outerHTML.replace(/class="num"/g,'class="n"').replace(/ id="cmpSTable"/,'');
    pages.push(`<section class="rp">${head}<h2>Somatotipo: evolución en la somatocarta</h2>${leg}<div style="display:flex;justify-content:center"><img src="${img.soma}" alt="Somatocarta" style="width:540px"></div>${st}<p class="note">${esc($('cmpSNote').textContent)}</p>${FOOT}</section>`); }
  if(img.ph.length) pages.push(`<section class="rp">${head}<h2>Proporcionalidad Phantom: comparación de perfiles</h2>${leg}<p class="note">Puntajes z respecto del Phantom (170,18 cm); franja gris ±1.</p><div class="phg">${img.ph.map(p=>`<figure><h3>${p.t}</h3><img src="${p.img}" alt="${p.t}"></figure>`).join('')}</div>${FOOT}</section>`);
  const notes=$('cmpNotes').value.replace(/\s+$/,''), lines=$('cmpBoxLines').checked;
  const used=ALLV.filter(k=>E.some(e=>isF(e.V[k])));
  pages.push(`<section class="rp">${head}${sec.indexOf('etm')>=0?`<h2>Error técnico de medición usado</h2><p class="note">El ETM de cada variable se toma del estudio de fiabilidad (paso «ETM por grupo»), de las réplicas M1–M3 de estas evaluaciones, de un valor por defecto (masa, estatura) o de la tolerancia ISAK, en ese orden, y se propaga a las variables derivadas por simulación de Monte Carlo.</p>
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
