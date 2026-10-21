/* Human observer. This endpoint and evaluator artifacts are never agent input. */
let materialsBusy=false,materialsFixed=false;
function materialNode(tag,text,cls){const e=document.createElement(tag);e.textContent=text;if(cls)e.className=cls;return e;}
function materialCurve(trials){
 const canvas=$('materialsProgress'),ctx=canvas.getContext('2d'),w=canvas.width,h=canvas.height;
 ctx.clearRect(0,0,w,h);ctx.fillStyle='#183d43';ctx.font='15px system-ui';
 if(!trials.length){ctx.fillText('No completed measurements yet.',35,45);return;}
 const scores=trials.map(t=>t.score_J_per_kg),max=Math.max(...scores)*1.12||1;
 const x=i=>70+i*(w-120)/Math.max(1,trials.length-1),y=v=>h-45-v/max*(h-80);
 ctx.strokeStyle='#bccac4';ctx.beginPath();ctx.moveTo(70,25);ctx.lineTo(70,h-45);ctx.lineTo(w-35,h-45);ctx.stroke();
 for(let i=0;i<4;i++){const v=max*i/3;ctx.fillText(v.toFixed(0),8,y(v)+5);}
 ctx.fillText('J/kg',12,20);ctx.strokeStyle='#256c63';ctx.lineWidth=3;ctx.beginPath();let best=0;
 scores.forEach((v,i)=>{best=Math.max(best,v);if(i)ctx.lineTo(x(i),y(best));else ctx.moveTo(x(i),y(best));});ctx.stroke();
 scores.forEach((v,i)=>{ctx.fillStyle='#ce7d32';ctx.beginPath();ctx.arc(x(i),y(v),6,0,Math.PI*2);ctx.fill();ctx.fillStyle='#183d43';ctx.fillText('Test '+(i+1),x(i)-20,h-14);});
}
async function pollMaterials(){
 if($('materialsSearch').classList.contains('hidden')||materialsBusy)return;materialsBusy=true;
 try{
  const data=await request('/api/materials-search'),select=$('materialsSelect'),prior=select.value;
  const signature=data.runs.map(r=>r.id+'|'+r.status).join('\n');
  if(select.dataset.signature!==signature){select.replaceChildren();for(const r of data.runs)option(select,r.name+' · '+r.status,r.id);select.dataset.signature=signature;}
  const requested=new URLSearchParams(location.search).get('materials');
  if(requested&&!materialsFixed&&!data.runs.some(r=>r.id===requested)){select.value='';$('materialsStatus').textContent='Requested campaign has no report yet: '+requested;return;}
  select.value=(!materialsFixed&&data.runs.some(r=>r.id===requested))?requested:(data.runs.some(r=>r.id===prior)?prior:(data.runs.at(-1)?.id||''));
  const r=data.runs.find(r=>r.id===select.value);if(!r){$('materialsStatus').textContent='No campaign evidence available';return;}
  $('materialsStatus').textContent=r.status+' · '+r.acquisition+' · '+(r.physical?'physical fixed-cell handling':'recorded-data contract only');
  $('materialsMetrics').replaceChildren();
  const trials=r.completed_trials||[],best=trials.length?Math.max(...trials.map(t=>t.score_J_per_kg)):null;
  for(const [label,value] of [['Tests completed',trials.length+' / '+(r.budget??'?')],['Best measured',best===null?'Not acquired':best.toFixed(1)+' J/kg'],['Model calls',r.costs?.calls??'No model / unavailable'],['Catalog',r.candidate_count??'Not started']]){
   const metric=materialNode('div',label,'stat');metric.append(materialNode('b',String(value)));$('materialsMetrics').append(metric);
  }
  $('materialsPending').textContent=r.active_candidate?'Recorded active specimen: '+r.active_candidate:r.pending_decision?.status==='requesting'?'Model decision request recorded; awaiting its response.':r.error||r.status_scope;
  materialCurve(trials);const decisionSignature=JSON.stringify([r.id,r.decisions,trials]),decisionRoot=$('materialsDecisions');
  if(decisionRoot.dataset.signature!==decisionSignature){decisionRoot.replaceChildren();decisionRoot.dataset.signature=decisionSignature;
  for(const d of r.decisions){
   const trial=trials.find(t=>t.candidate===d.candidate),card=materialNode('article','','card');
   card.append(materialNode('h4','Test '+d.index+' · '+d.candidate),materialNode('p',d.method));
   if(d.method?.startsWith('actual LLM'))card.append(materialNode('p','Public model explanation · not independently fact-checked','caption'));
   card.append(materialNode('p',d.rationale||'No explanation recorded'));
   if(d.explanation_declared_candidate&&d.explanation_declared_candidate!==d.candidate)card.append(materialNode('p','Earlier explanation names '+d.explanation_declared_candidate+'; the actual selected experiment is '+d.candidate+'. Both model calls are retained.','notice'));
   card.append(materialNode('p',d.observations_used+' prior measurements · '+d.remaining_before+' tests remaining before choice','caption'));
   if(trial)card.append(materialNode('p',(Number.isFinite(trial.mass_kg)&&Number.isFinite(trial.author_reported_energy_J)?(trial.mass_kg*1000).toFixed(3)+' g measured · '+trial.author_reported_energy_J.toFixed(3)+' J from published record → ':'Recorded public score: ')+trial.score_J_per_kg.toFixed(1)+' J/kg'));
   if(trial?.physics_steps)card.append(materialNode('p',trial.physics_steps+' actual physics steps · '+trial.peak_monitored_contact_N.toFixed(3)+' N monitored contact peak','caption'));
   const details=document.createElement('details');details.append(materialNode('summary','Inspect acquisition estimates'),materialNode('pre',json(d.predictions)));card.append(details);$('materialsDecisions').append(card);
  }
  }
  const frames=$('materialsFrames'),frameSignature=r.frames.join('|');
  if(frames.dataset.signature!==frameSignature){frames.replaceChildren();frames.dataset.signature=frameSignature;for(const path of r.frames){const card=materialNode('figure','','card'),img=document.createElement('img');img.src='/'+path;img.alt='Actual fixed-cell physical specimen handling';card.append(img,materialNode('figcaption',path.split('/').at(-1),'caption'));frames.append(card);}}
  $('materialsEvidence').textContent=json({status_scope:r.status_scope,physical_audit:r.physical_audit,scientist_audit:r.scientist_audit,terminal_evaluator_result:r.result,costs:r.costs,error:r.error});
  $('materialsSource').href='/'+r.qualification;
 }catch(e){$('materialsStatus').textContent=e.message;}finally{materialsBusy=false;}
}
$('materialsSelect').onchange=()=>{materialsFixed=true;const url=new URL(location.href);url.searchParams.set('view','materialsSearch');url.searchParams.set('materials',$('materialsSelect').value);history.replaceState(null,'',url);pollMaterials();};
document.querySelector('[data-tab="materialsSearch"]').addEventListener('click',pollMaterials);
setInterval(pollMaterials,2000);
if(new URLSearchParams(location.search).get('view')==='materialsSearch'){tab('materialsSearch');pollMaterials();}
