
(function(){
'use strict';
var C=window.ORION_COMMON, app=document.getElementById('app'), sel=document.getElementById('wk'), tabs=document.getElementById('tabs');
var cache={}, ALERTS_W=960, FLEET_W=1300;
function fmt(n){return Number(n).toLocaleString('en-US')}
function esc(t){return String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;')}
function f1(x){return x.toFixed(1)}
// ---------------------------------------------------------------- selector and address
C.weeks.forEach(function(w){var o=document.createElement('option');o.value=w.no;o.textContent=w.kind+' week '+w.no;sel.appendChild(o)});
function state(){
  var h=location.hash.replace(/^#\/?/,''), q=h.split('?'), route=q[0]||'alerts', p=new URLSearchParams(q[1]||'');
  if(['alerts','pc','fleet','results'].indexOf(route)<0) route='alerts';
  var w=parseInt(p.get('week'),10); if(!C.weeks.some(function(x){return x.no===w})) w=C.default_week;
  return {route:route, week:w, rows:parseInt(p.get('rows'),10), pc:parseInt(p.get('pc'),10)};
}
function go(route,week,extra){var s='#/'+route+'?week='+week; if(extra) s+='&'+extra; location.hash=s}
sel.addEventListener('change',function(){go(state().route,parseInt(sel.value,10))});
function chrome(st){
  sel.value=String(st.week);
  Array.prototype.forEach.call(tabs.children,function(a){var r=a.getAttribute('data-route');a.href='#/'+r+'?week='+st.week;a.className=(r===st.route)?'on':''});
}
function snap(){var r=document.querySelectorAll('.wrap');r.forEach(function(e){e.style.minHeight=''});r.forEach(function(e){e.style.minHeight=Math.ceil(e.getBoundingClientRect().height)+'px'})}
function ready(){snap();document.body.setAttribute('data-ready',String(Date.now()))}
// ---------------------------------------------------------------- data files (scripts that set a variable; no fetch)
function load(url,cb){
  if(cache[url]){cb();return}
  var s=document.createElement('script');s.src=url;s.charset='utf-8';
  s.onload=function(){cache[url]=1;cb()};s.onerror=function(){app.innerHTML='<div class="wrap" style="width:960px"><section class="card"><h2>Data file missing</h2><p class="sub">'+esc(url)+'</p></section></div>'};
  document.head.appendChild(s);
}
function region(id,inner,w){return '<div class="wrap" id="'+id+'" style="width:'+w+'px">'+inner+'</div>'}
// ---------------------------------------------------------------- page 1
function rowHtml(W,r){
  var S=W.S, s=function(i){return esc(S[i])};
  var rd=r[6]>=0?'<div style="margin-top:4px" class="mut">Reading: '+s(r[6])+'</div>':'';
  var reason=r[5]>=0?s(r[5]):'–';
  return '<tr'+(r[13]>=0?' data-pc="'+r[0]+'"':'')+'><td class="num mut" style="padding-left:4px">'+fmt(r[0])+'</td><td><b>PC '+fmt(r[0])+'</b><div class="mut">'+s(r[1])+' · '+s(r[2])+'</div></td><td><span class="pill">'+s(r[3])+'</span></td>'
    +'<td class="num"><b>'+s(r[4])+'</b></td><td>'+reason+rd+'</td><td>'+s(r[7])+'</td><td>'+s(r[8])+'</td><td><span class="st'+(r[10]?' good':'')+'">'+s(r[9])+'</span></td></tr>';
}
function renderAlerts(st,W){
  var PER=C.rows_per_page, n=W.rows.length, start=st.rows>=1?st.rows:1; if(start>n) start=n;
  start=Math.floor((start-1)/PER)*PER+1;
  var end=Math.min(start+PER-1,n), rows=W.rows.slice(start-1,end);
  var colg=C.col_widths.map(function(w){return '<col style="width:'+w+'px">'}).join(''), ths=C.cols.map(function(c){return '<th>'+c+'</th>'}).join('');
  var card='<section class="card" style="padding:14px 10px"><div style="padding:0 8px 8px"><h2>Alert list</h2><p class="sub">Top '+C.list_pct+'% list of '+W.kind.toLowerCase()+' week '+W.no+' ('+fmt(n)+' PCs), rows '+fmt(start)+'–'+fmt(end)+', ranked by the chance of a ticket in the next 7 days</p></div>'
    +'<table style="table-layout:fixed"><colgroup>'+colg+'</colgroup><thead><tr>'+ths+'</tr></thead><tbody id="rows">'+rows.map(function(r){return rowHtml(W,r)}).join('')+'</tbody></table></section>';
  var r0=rows[0], m=C.message[r0[11]];
  var step=r0[12]>=0?esc(W.S[r0[12]])+'.':C.no_step;
  var msg='<section class="card"><h2>Example alert message</h2><p class="sub">Alert for PC '+fmt(r0[0])+' (example wording)</p><div class="alertbox" style="margin-top:12px"><div style="font-weight:700;letter-spacing:.05em;color:var(--deep)">PC HEALTH ALERT</div>'
    +'<div style="font-size:19px;font-weight:700;margin:4px 0 6px">'+esc(m[0])+'</div><div>'+esc(m[1])+'</div><div style="margin-top:8px"><b>Suggested step:</b> <span>'+step+'</span></div>'
    +'<div style="margin-top:12px"><span class="btn">Show me how</span><span class="btn o">See why</span></div></div><p class="sub" style="margin-top:10px">'+esc(C.msg_footer)+'</p></section>';
  var pager='<div class="pager" id="pager"><button id="prev"'+(start<=1?' disabled':'')+'>Previous</button><span class="mid"><span id="rng">Rows '+fmt(start)+'–'+fmt(end)+' of '+fmt(n)+'</span>'
    +'<label>Go to row <input id="jump" type="number" min="1" max="'+n+'" aria-label="Row number"></label><button id="go">Go</button></span><button id="next"'+(end>=n?' disabled':'')+'>Next</button></div>';
  app.style.width=ALERTS_W+'px';
  app.innerHTML=region('r-4-7a',C.tiles+card,ALERTS_W)+pager+region('r-4-7b',msg,ALERTS_W);
  document.getElementById('prev').onclick=function(){go('alerts',st.week,'rows='+Math.max(1,start-PER))};
  document.getElementById('next').onclick=function(){go('alerts',st.week,'rows='+(start+PER))};
  var jump=document.getElementById('jump');
  function doJump(){var v=parseInt(jump.value,10); if(v>=1) go('alerts',st.week,'rows='+Math.min(v,n))}
  document.getElementById('go').onclick=doJump; jump.onkeydown=function(e){if(e.key==='Enter') doJump()};
  document.getElementById('rows').onclick=function(e){var tr=e.target.closest('tr[data-pc]'); if(tr) go('pc',st.week,'pc='+tr.getAttribute('data-pc'))};
}
// ---------------------------------------------------------------- page 2 (markup of v6 region_48a / region_48b, from the per-PC record)
function chartSvg(P,W){
  var S=W.S, vals=P.v, rep=P.rep, n=vals.length, Wd=890,H=300,L=44,R=878,T=14,Bt=52, top=P.top;
  var X=function(i){return L+i*(R-L)/(n-1)}, Y=function(v){return T+(1-v/top)*(H-T-Bt)};
  var o=['<svg viewBox="0 0 '+Wd+' '+H+'" width="100%" role="img" aria-label="'+esc(S[P.tt])+' over the last '+P.nd+' days" style="display:block;font-family:inherit">'];
  P.ticks.forEach(function(t){o.push('<line x1="'+L+'" x2="'+R+'" y1="'+f1(Y(t[0]))+'" y2="'+f1(Y(t[0]))+'" stroke="#E2E8F0"/><text x="'+(L-8)+'" y="'+f1(Y(t[0])+5)+'" text-anchor="end" font-size="15" fill="#475569">'+t[1]+'</text>')});
  var segs=[],seg=[],i;
  for(i=0;i<n;i++){if(vals[i]!==null) seg.push(i); else if(seg.length){segs.push(seg);seg=[]}}
  if(seg.length) segs.push(seg);
  segs.forEach(function(s){if(s.length>1) o.push('<polyline points="'+s.map(function(i){return f1(X(i))+','+f1(Y(vals[i]))}).join(' ')+'" fill="none" stroke="#1D4ED8" stroke-width="2.5" stroke-linejoin="round"/>')});
  for(i=0;i<n;i++) if(vals[i]!==null) o.push('<circle cx="'+f1(X(i))+'" cy="'+f1(Y(vals[i]))+'" r="3" fill="#1D4ED8"/>');
  for(i=0;i<n;i++) if(rep.charAt(i)==='0') o.push('<line x1="'+f1(X(i))+'" x2="'+f1(X(i))+'" y1="'+T+'" y2="'+(H-Bt)+'" stroke="#CBD5E1" stroke-dasharray="3 4"/>');
  var pk=0; for(i=1;i<n;i++) if(vals[i]!==null && (vals[pk]===null || vals[i]>vals[pk])) pk=i;
  var ax=Math.min(Math.max(X(pk),L+45),R-45);
  o.push('<circle cx="'+f1(X(pk))+'" cy="'+f1(Y(vals[pk]))+'" r="6" fill="#fff" stroke="#B91C1C" stroke-width="2.2"/><text x="'+f1(ax)+'" y="'+f1(Math.max(Y(vals[pk])-12,16))+'" text-anchor="middle" font-size="15" font-weight="700" fill="#B91C1C">peak '+S[P.pk]+'</text>');
  o.push('<text x="'+L+'" y="'+(H-28)+'" font-size="15" fill="#475569">'+P.nd+' days ago</text><text x="'+R+'" y="'+(H-28)+'" text-anchor="end" font-size="15" fill="#475569">Friday</text>');
  o.push('<line x1="'+L+'" x2="'+(L+22)+'" y1="'+(H-8)+'" y2="'+(H-8)+'" stroke="#1D4ED8" stroke-width="2.5"/><circle cx="'+(L+11)+'" cy="'+(H-8)+'" r="3" fill="#1D4ED8"/><text x="'+(L+30)+'" y="'+(H-3)+'" font-size="15" fill="#475569">a day with a reading</text>');
  o.push('<line x1="'+(L+230)+'" x2="'+(L+230)+'" y1="'+(H-17)+'" y2="'+H+'" stroke="#94A3B8" stroke-dasharray="3 3"/><text x="'+(L+240)+'" y="'+(H-3)+'" font-size="15" fill="#475569">a day with no reading (the line is broken)</text></svg>');
  return o.join('');
}
function region48a(P,W,example){
  var S=W.S, s=function(i){return esc(S[i])}, issue=C.issues[P.i];
  var head='<section class="card" style="display:flex;justify-content:space-between;gap:12px;align-items:center"><div><h1>'+(example?'Example PC':'PC '+fmt(P.r))+'</h1><p class="sub">'+s(P.c)+' · '+s(P.m)+' · reporting on '+P.dr+' of the last '+P.nd+' days · '+P.t90+' past tickets in 90 days</p></div>'
    +'<div style="display:flex;gap:16px;align-items:center"><div><div class="mut">Likely issue</div><span style="white-space:nowrap"><span class="pill">'+esc(issue)+'</span></span></div><div><div class="mut">Chance (ranking score)</div><div style="font-size:26px;font-weight:700;color:var(--blue)">'+s(P.ch)+'</div></div>'
    +'<div><div class="mut">What happened</div><span class="st'+(P.sg?' good':'')+'" style="white-space:nowrap">'+s(P.st)+'</span></div></div></section>';
  var chart='<section class="card"><h2>'+s(P.tt)+', last '+P.nd+' days</h2><p class="sub">The reading behind the alert, one value a day; the red ring marks the highest day</p><div style="margin-top:8px">'+chartSvg(P,W)+'</div></section>';
  var why=P.why.map(function(w,i){return '<div style="padding:9px 0;border-top:'+(i===0?'0':'1px solid var(--line)')+'"><div style="font-weight:700">'+s(w[0])+'</div><div class="mut">'+s(w[1])+'</div><div class="bar" style="margin-top:5px"><i style="width:'+w[2]+'%"></i></div></div>'}).join('');
  var whyC='<section class="card"><h2>Why this PC is on the list</h2><p class="sub" style="margin-bottom:4px">Inputs that raised its chance the most</p>'+why+'</section>';
  var rows=P.chn.map(function(c){var b=(c[0]===P.i);return '<div class="row" style="grid-template-columns:118px 1fr 62px;padding:4px 0"><span'+(b?' style=font-weight:700':'')+'>'+esc(C.issues[c[0]])+'</span><div class="bar"><i style="width:'+c[2]+'%"></i></div><span class="num" style="text-align:right'+(b?';font-weight:700':'')+'">'+s(c[1])+'</span></div>'}).join('');
  var chC='<section class="card"><h2>Chance (ranking score), by issue</h2><p class="sub" style="margin-bottom:6px">Calibrated, for each of the eight issues</p>'+rows+'</section>';
  return head+chart+'<div style="display:grid;grid-template-columns:1fr 1fr;gap:14px">'+whyC+chC+'</div>';
}
function wrapText(t,n){var out=[],cur='';t.split(/\s+/).forEach(function(w){if(cur.length+w.length+1>n&&cur){out.push(cur);cur=w}else cur=(cur+' '+w).trim()});out.push(cur);return out}
function num(x){return String(x)}
function graphSvg(P,W){
  var S=W.S, f1l=P.fx.length?S[P.fx[0][0]]:C.no_fix, fl=wrapText(f1l,20), nh=Math.max(54,21*fl.length+14), mm=esc(S[P.m]), is=esc(C.issues[P.i]);
  var texts=fl.map(function(t,j){return '<text x="743" y="'+num(145-10.5*(fl.length-1)+21*j+5)+'" text-anchor="middle" font-size="15" font-weight="600" fill="#1E40AF">'+esc(t)+'</text>'}).join('');
  return '<svg viewBox="0 0 890 290" width="100%" role="img" aria-label="Graph path from this PC to the likely fix" style="display:block;font-family:inherit"><defs><marker id="pa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#64748B"/></marker></defs>'
    +'<g fill="none" stroke="#64748B" stroke-width="1.8"><path d="M150 145H290" marker-end="url(#pa)"/><path d="M80 118V70" marker-end="url(#pa)"/><path d="M80 172V220" marker-end="url(#pa)"/><path d="M510 145H600" marker-end="url(#pa)"/><path d="M168 42H400V114" marker-end="url(#pa)"/></g>'
    +'<rect x="10" y="118" width="140" height="54" rx="9" fill="#1D4ED8"/><text x="80" y="151" text-anchor="middle" font-size="16" font-weight="700" fill="#fff">This PC</text>'
    +'<rect x="10" y="14" width="158" height="56" rx="9" fill="none" stroke="#94A3B8"/><text x="89" y="48" text-anchor="middle" font-size="15" fill="currentColor">'+mm+'</text>'
    +'<rect x="10" y="220" width="158" height="56" rx="9" fill="none" stroke="#94A3B8"/><text x="89" y="254" text-anchor="middle" font-size="15" fill="currentColor">'+is+'</text>'
    +'<rect x="290" y="114" width="220" height="62" rx="9" fill="none" stroke="#94A3B8"/><text x="400" y="141" text-anchor="middle" font-size="15" font-weight="600" fill="currentColor">Past tickets</text><text x="400" y="162" text-anchor="middle" font-size="15" fill="#64748B">this PC and model</text>'
    +'<rect x="600" y="'+num(145-nh/2)+'" width="286" height="'+nh+'" rx="9" fill="#EFF4FF" stroke="#1D4ED8"/>'+texts+'</svg>';
}
function region48b(P,W){
  var S=W.S, ords=['first choice','second','third'], steps=C.steps[P.i].map(function(t,i){return '<div class="step" style="margin-top:8px"><span class="n">'+(i+1)+'</span><div>'+esc(t)+'</div></div>'}).join('');
  var stepsC='<section class="card"><h2>Standard steps</h2><p class="sub">For the alert\'s top issue: '+esc(C.issues_full[P.i])+'</p>'+steps+'</section>';
  var fx=P.fx.map(function(f,j){return '<div class="step'+(j===0?' f':'')+'" style="margin-top:8px"><span class="n">'+(j+1)+'</span><div><b>'+esc(S[f[0]])+' (ranker\'s #'+f[1]+')</b><div class="mut">'+ords[j]+'</div></div></div>'}).join('');
  if(!P.fx.length) fx='<div class="step" style="margin-top:8px"><div>'+esc(C.no_fix_long)+'</div></div>';
  var fxC='<section class="card"><h2>Likely fix from past tickets</h2><p class="sub">Fixes from the ranker\'s top 10 that fit this issue, in the ranker\'s order</p>'+fx+'</section>';
  var tm=P.tm.map(function(t,j){return '<div style="display:flex;justify-content:space-between;padding:8px 0;border-top:'+(j===0?'0':'1px solid var(--line)')+'"><span style="font-weight:'+(j===0?700:400)+'">'+esc(S[t])+'</span><span class="mut">'+ords[j]+'</span></div>'}).join('');
  var tmC='<section class="card"><h2>Team if a ticket opens</h2><div style="margin-top:6px">'+tm+'</div></section>';
  var grC='<section class="card"><h2>How the graph found it</h2><p class="sub">Strongest path from this PC to the first fix</p><div style="margin-top:8px">'+graphSvg(P,W)+'</div></section>';
  return '<div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;align-items:start"><div style="display:flex;flex-direction:column;gap:14px">'+stepsC+'</div><div style="display:flex;flex-direction:column;gap:14px">'+fxC+tmC+'</div></div>'+grC;
}
function renderPC(st,W){
  var P=null, example=false, row;
  if(st.pc>=1 && W.rows[st.pc-1] && W.rows[st.pc-1][13]>=0){P=W.pcs[W.rows[st.pc-1][13]]}
  if(!P && W.example>=1){P=W.pcs[W.rows[W.example-1][13]]; example=true}
  app.style.width=ALERTS_W+'px';
  if(!P){app.innerHTML=region('r-4-8a','<section class="card"><h1>Example PC</h1><p class="sub">'+esc(W.kind==='Test'?C.no_example_test:C.no_example)+'</p></section>',ALERTS_W);return}
  app.innerHTML=region('r-4-8a',region48a(P,W,example),ALERTS_W)+region('r-4-8b',region48b(P,W),ALERTS_W);
}
// ---------------------------------------------------------------- pages 3 and 4
function renderStatic(st,which){
  app.style.width=FLEET_W+'px';
  app.innerHTML=region(which==='fleet'?'r-4-9':'r-4-10',(which==='fleet'?window.ORION_FLEET:window.ORION_RESULTS).html,FLEET_W);
}
// ---------------------------------------------------------------- router
function render(){
  var st=state(); chrome(st);
  var done=function(){chrome(st);ready()};
  document.body.removeAttribute('data-ready');
  if(st.route==='fleet'||st.route==='results'){load('data/'+st.route+'.js',function(){renderStatic(st,st.route);done()});return}
  load('data/week_'+st.week+'.js',function(){
    var W=window.ORION_WEEKS[st.week];
    if(st.route==='alerts') renderAlerts(st,W); else renderPC(st,W);
    done();
  });
}
window.addEventListener('hashchange',render);
if(document.fonts&&document.fonts.ready){document.fonts.ready.then(render)}else render();
})();
