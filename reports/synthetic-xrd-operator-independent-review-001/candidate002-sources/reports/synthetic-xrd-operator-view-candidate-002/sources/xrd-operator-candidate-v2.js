'use strict';
(() => {
 const el=id=>document.getElementById(id), state={data:null,caseId:0,method:'reference_and_reacquisition',scanId:null};
 const node=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
 const pct=v=>(v*100).toFixed(2), number=v=>v.toLocaleString('en-US');
 function activeCase(){return state.data.cases[state.caseId];}
 function activeMethod(){return activeCase().methods[state.method];}
 function currentScan(){return activeMethod().scans.find(s=>s.id===state.scanId);}
 function selectedScan(scans,old){return scans.some(s=>s.id===old)?old:(scans.findLast(s=>s.specimen==='unknown'&&s.window==='broad')||scans[0]).id;}
 function updateCases(){
  const tabs=el('cases');tabs.replaceChildren();
  state.data.cases.forEach(c=>{const b=node('button',c.label);b.type='button';b.setAttribute('role','tab');b.setAttribute('aria-selected',String(c.id===state.caseId));b.addEventListener('click',()=>{state.caseId=c.id;state.scanId=null;render();});tabs.append(b);});
 }
 function methodCards(){
  for(const [id,policy] of [['nominal','nominal'],['joint','reference_and_reacquisition']]){
   const m=activeCase().methods[policy],ok=m.post_episode_evaluator.accurate;
   el(id+'-value').textContent=pct(m.reported_fraction);el(id+'-scans').textContent=number(m.scan_count);el(id+'-ticks').textContent=number(m.time_ticks);
   el(id+'-track').style.width=(m.reported_fraction*100)+'%';
   el(id+'-state').textContent='POST-EPISODE · '+(ok?'ACCURATE':'BIASED REPORT');el(id+'-state').className='badge '+(ok?'accurate':'biased');
  }
 }
 function scanControls(){
  el('method').value=state.method;const scans=activeMethod().scans;
  state.scanId=selectedScan(scans,state.scanId);el('scan').replaceChildren();
  scans.forEach(s=>{const o=node('option',`${s.id} · ${s.specimen} · ${s.window} · ${number(s.bins)} bins`);o.value=s.id;el('scan').append(o);});
  el('scan').value=state.scanId;
 }
 function svgNode(tag,attrs,text){const n=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [k,v] of Object.entries(attrs||{}))n.setAttribute(k,String(v));if(text!==undefined)n.textContent=text;return n;}
 function spectrum(){
  const svg=el('spectrum'),s=currentScan();svg.replaceChildren();
  const W=1000,H=310,left=65,right=20,top=22,bottom=45,pw=W-left-right,ph=H-top-bottom;
  const logarithmic=el('log').checked, transform=v=>logarithmic?Math.log10(1+v):v;
  const xmax=s.edges_degree.at(-1),xmin=s.edges_degree[0],ymax=Math.max(...s.counts.map(transform),1);
  const x=v=>left+(v-xmin)/(xmax-xmin)*pw,y=v=>top+ph-transform(v)/ymax*ph;
  for(let i=0;i<=4;i++){
   const yy=top+ph-i/4*ph,value=logarithmic?Math.pow(10,ymax*i/4)-1:ymax*i/4;
   svg.append(svgNode('line',{x1:left,y1:yy,x2:W-right,y2:yy,class:'grid'}));
   svg.append(svgNode('text',{x:left-10,y:yy+4,'text-anchor':'end'},number(Math.round(value))));
   const xx=left+pw*i/4,angle=xmin+(xmax-xmin)*i/4;
   svg.append(svgNode('text',{x:xx,y:H-bottom+22,'text-anchor':'middle'},angle.toFixed(2)));
  }
  let path='';s.counts.forEach((c,i)=>{const xx=x((s.edges_degree[i]+s.edges_degree[i+1])/2);path+=(i?'L':'M')+xx.toFixed(3)+','+y(c).toFixed(3);});
  svg.append(svgNode('path',{d:path,class:'spectrum'}));
  svg.append(svgNode('text',{x:W/2,y:H-3,'text-anchor':'middle'},'2θ (degrees)'));
  svg.append(svgNode('text',{x:left,y:14},logarithmic?'Detector counts · log(1 + count)':'Detector counts'));
  svg.setAttribute('aria-label',`${s.bins} full acquired detector bins, ${s.specimen} ${s.window} scan. No generated fit curve.`);
  el('scan-summary').textContent=`${number(s.bins)} / ${number(s.bins)} raw bins · ${number(s.total_counts)} total counts · exposure ${s.exposure} · ${xmin.toFixed(2)}–${xmax.toFixed(2)}°`;
  svg.onpointermove=event=>{const rect=svg.getBoundingClientRect(),v=(event.clientX-rect.left)/rect.width*W;
   const fraction=Math.max(0,Math.min(.999999,(v-left)/pw)),i=Math.floor(fraction*s.bins);
   el('hover').textContent=`Bin ${i+1}: ${s.edges_degree[i].toFixed(3)}–${s.edges_degree[i+1].toFixed(3)}° · ${number(s.counts[i])} counts`;};
  svg.onpointerleave=()=>{el('hover').textContent='Move across the spectrum to inspect a bin.';};
 }
 function timeline(){
  const m=activeMethod(),list=el('timeline');list.replaceChildren();
  el('method-cost').textContent=`${m.scan_count} scans · ${number(m.time_ticks)} ticks · ${m.synthetic_seconds.toFixed(2)} idealized synthetic seconds`;
  m.timeline.forEach(step=>{const li=node('li'),title=step.action==='acquire'?`Acquire ${step.specimen}`:step.action==='analyze'?`Analyze · ${step.mode==='nominal'?'nominal':'reference calibrated'}`:'Report fraction';
   li.append(node('b',title));
   if(step.action==='acquire')li.append(node('span',`${step.window} window · ${number(step.bins)} bins · ${step.scan_id}`));
   else if(step.action==='analyze')li.append(node('span',`${pct(step.anatase_mass_fraction)}% anatase · point estimate; CI unqualified`));
   else li.append(node('span',`${pct(step.anatase_mass_fraction)}% anatase · actual recorded command`));
   li.append(node('small',`${number(step.start_tick)} → ${number(step.end_tick)} ticks (+${number(step.time_cost_ticks)})`));list.append(li);
  });
 }
 function evaluation(){
  const c=activeCase(),box=el('evaluation');box.replaceChildren();const truth=c.post_episode_evaluator.construction_anatase_mass_fraction;
  box.append(node('p',`Construction truth: ${pct(truth)}% anatase. Declared absolute tolerance: ±${pct(c.post_episode_evaluator.tolerance)} percentage points. Human-only evaluator record.`));
  const table=node('table'),head=node('tr');['Recorded method','Public report','Absolute error','Post-episode judgment'].forEach(t=>head.append(node('th',t)));table.append(head);
  for(const policy of ['nominal','reference_and_reacquisition']){const m=c.methods[policy],row=node('tr');
   [policy==='nominal'?'Nominal':'Joint reference + broad',pct(m.reported_fraction)+'%',pct(m.post_episode_evaluator.absolute_fraction_error)+' percentage points',m.post_episode_evaluator.accurate?'Within tolerance':'Accepted biased fraction'].forEach(t=>row.append(node('td',t)));table.append(row);}
  box.append(table);
 }
 function provenance(){
  const box=el('provenance');box.replaceChildren();box.append(node('p',state.data.scope.limitation));box.append(node('p',state.data.scope.joint_intervention));
  const list=node('ul');for(const policy of ['nominal','reference_and_reacquisition']){const src=activeCase().methods[policy].source,li=node('li'),a=node('a',policy+' · original public trace JSON');a.href=src.href;a.target='_blank';a.rel='noopener';li.append(a,node('br'),node('code','SHA-256 '+src.sha256));list.append(li);}box.append(list);
  const r=state.data.independent_review,p=node('p'),a=node('a',`${r.checks_passed} independent result checks · public summary`);a.href=r.href;a.target='_blank';a.rel='noopener';p.append(a,node('br'),node('code','Original private-review digest (not served): '+r.sha256));box.append(p);
  const manifest=node('a','Exact published-file checksum manifest');manifest.href='manifest.json';manifest.target='_blank';manifest.rel='noopener';box.append(manifest);
 }
 function render(){updateCases();methodCards();scanControls();spectrum();timeline();evaluation();provenance();}
 async function main(){
  const manifest=await fetch('manifest.json',{cache:'no-store'}).then(r=>{if(!r.ok)throw Error('Manifest unavailable');return r.json();});
  const response=await fetch('data.json',{cache:'no-store'});if(!response.ok)throw Error('Recorded projection unavailable');
  const raw=await response.arrayBuffer(),hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',raw)),x=>x.toString(16).padStart(2,'0')).join('');
  if(hash!==manifest.files['data.json'])throw Error('Projection checksum mismatch');
  state.data=JSON.parse(new TextDecoder().decode(raw));
  if(state.data.schema_version!=='synthetic-xrd-operator-view-candidate-2'||state.data.cases.length!==4||!state.data.scope.both_policies_scripted)throw Error('Unexpected replay scope');
  el('method').addEventListener('change',()=>{state.method=el('method').value;state.scanId=null;render();});
  el('scan').addEventListener('change',()=>{state.scanId=el('scan').value;spectrum();});el('log').addEventListener('change',spectrum);
  document.querySelectorAll('[data-method]').forEach(b=>b.addEventListener('click',()=>{state.method=b.dataset.method;state.scanId=null;render();el('method').focus();}));render();
 }
 main().catch(error=>{el('error').hidden=false;el('error').textContent='Recorded view could not be verified: '+error.message;});
})();
