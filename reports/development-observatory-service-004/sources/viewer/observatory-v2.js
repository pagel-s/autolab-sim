const $ = id => document.getElementById(id);
const text = (id, value) => { $(id).textContent = value ?? 'Pending'; };
const el = (tag, content, cls) => { const n = document.createElement(tag); if(content != null)n.textContent=content; if(cls)n.className=cls; return n; };
function draw(samples) {
  const svg=$('contact-plot'); svg.replaceChildren(); if(!samples.length)return;
  const ns='http://www.w3.org/2000/svg', max=Math.max(...samples.map(s=>s.update_um),.01)*1.15;
  const add=(tag,attrs,content)=>{const n=document.createElementNS(ns,tag);Object.entries(attrs).forEach(([k,v])=>n.setAttribute(k,v));if(content!=null)n.textContent=content;svg.append(n);return n;};
  for(let i=0;i<=4;i++){const y=250-i*52;add('line',{x1:60,y1:y,x2:725,y2:y,stroke:'#28374a'});add('text',{x:48,y:y+4,fill:'#9eafc5','text-anchor':'end','font-size':11},(max*i/4).toFixed(2));}
  const x=i=>60+665*i/95,y=v=>250-208*v/max;
  add('polyline',{points:samples.map(s=>`${x(s.iteration)},${y(s.update_um)}`).join(' '),fill:'none',stroke:'#7fd9d1','stroke-width':2});
  samples.forEach(s=>{const n=add('circle',{cx:x(s.iteration),cy:y(s.update_um),r:4,fill:'#7fd9d1'});const tip=document.createElementNS(ns,'title');tip.textContent=`Iteration ${s.iteration}: ${s.update_um.toFixed(5)} µm`;n.append(tip);});
  [0,31,63,95].forEach(i=>add('text',{x:x(i),y:274,fill:'#9eafc5','text-anchor':'middle','font-size':11},i));
  add('text',{x:60,y:22,fill:'#e7edf6','font-size':12},'Maximum measured update (µm)');
  add('text',{x:725,y:295,fill:'#9eafc5','text-anchor':'end','font-size':11},'Solver iteration');
}
function render(data){
  text('software-count',data.software.tests?.toLocaleString()); text('software-status',`${data.software.status} · source stability ${data.software.source_stable===true?'verified':'unresolved'}`);
  text('physics-count',data.physics.actual_steps);text('model-count',data.biology.actual_calls);text('acquisition-count',data.biology.new_acquisitions);
  text('room-scope',data.native_room.scope);text('physics-scope',data.physics.scope);text('residual-scope',data.physics.residual_scope);text('biology-scope',data.biology.provider);
  text('physics-qualification',`Force qualification: ${String(data.physics.force_qualified??'pending')} · Full protocol: ${String(data.physics.profile_qualified??'pending')} · Full lab: ${String(data.physics.full_lab_qualified??'pending')}`);
  const kind=data.biology.final?.kind??(data.biology.status==='pending'?'Pending':'No final conclusion');
  text('biology-result',`${kind} · execution integrity ${data.biology.integrity===true?'passed':data.biology.integrity===false?'failed':'pending or stale'}. Recorded source recommendation completed: ${String(data.biology.recorded_source_recommendation_completed??'pending or stale')}.`);
  const expanded=new Set([...$('decisions').querySelectorAll('details[open]')].map(n=>n.dataset.decision));
  const decisions=$('decisions');decisions.replaceChildren();
  if(!data.biology.decisions.length)decisions.append(el('p','No recorded decision yet.','fine'));
  data.biology.decisions.forEach(d=>{const card=el('article',null,'decision');card.append(el('small',`Decision ${(d.index??0)+1} · ${d.status??'pending'}`),el('p',d.explanation??'Model output has not been recorded.'),el('pre',d.command?JSON.stringify(d.command,null,2):'Command pending'));
    if(d.response){const details=el('details');details.dataset.decision=String(d.index);details.open=expanded.has(String(d.index));details.append(el('summary','Actual tool response'),el('pre',JSON.stringify(d.response,null,2)));card.append(details);}decisions.append(card);});
  draw(data.physics.samples);const table=el('table');const head=el('tr');['Iteration','Update µm','Frozen z-residual RMS N'].forEach(v=>head.append(el('th',v)));table.append(head);
  data.physics.samples.forEach(s=>{const row=el('tr');[s.iteration,s.update_um.toFixed(5),s.residual_rms_N.toFixed(6)].forEach(v=>row.append(el('td',v)));table.append(row);});$('contact-table').replaceChildren(table);
  const sources=$('sources');sources.replaceChildren();data.sources.forEach(s=>{const row=el('div',null,'source');const label=el(s.receipt_available?'a':'span',s.path);if(s.receipt_available){label.href=`/api/receipt?id=${encodeURIComponent(s.id)}&sha=${encodeURIComponent(s.receipt_sha256)}`;label.target='_blank';label.rel='noopener';}row.append(label,el('br'),el('code',`Source SHA256: ${s.sha256}`));if(s.receipt_sha256)row.append(el('br'),el('code',`Public projection SHA256: ${s.receipt_sha256}`));sources.append(row);});
  text('updated',`Read ${new Date().toLocaleTimeString()} · recorded evidence`);text('error',data.missing.length?`Missing records: ${data.missing.join(', ')}.`:'');
}
let busy=false;
async function refresh(){if(busy)return;busy=true;try{const r=await fetch('/api/evidence',{cache:'no-store'});if(!r.ok)throw Error(`Evidence unavailable (${r.status})`);render(await r.json());}catch(e){text('error',`${e.message}. Existing displayed evidence has not been refreshed.`);}finally{busy=false;}}
$('refresh').addEventListener('click',refresh);
document.querySelectorAll('[role=tab]').forEach(button=>button.addEventListener('click',()=>{document.querySelectorAll('[role=tab]').forEach(b=>{const selected=b===button;b.setAttribute('aria-selected',String(selected));$(b.dataset.panel+'-panel').hidden=!selected;});}));
refresh();setInterval(refresh,15000);
