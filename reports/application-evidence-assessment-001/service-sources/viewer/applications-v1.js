'use strict';
let catalog, current, latest, selectedDecision=null, generation=0;
const $=id=>document.getElementById(id);
const text=(id,value)=>{$(id).textContent=value??'Not recorded';};
const node=(tag,content,cls)=>{const n=document.createElement(tag);if(content!==undefined)n.textContent=content;if(cls)n.className=cls;return n;};
const receipt=s=>'/evidence?'+new URLSearchParams({path:s.path,sha256:s.sha256});
const link=(label,s)=>{const a=node('a',label);a.href=receipt(s);a.target='_blank';a.rel='noopener';return a;};
const readable=s=>String(s??'not recorded').replaceAll('_',' ');
const format=x=>Number.isFinite(x)?x.toLocaleString(undefined,{maximumFractionDigits:3}):'Not recorded';
async function get(url){const response=await fetch(url,{cache:'no-store'});const data=await response.json();if(!response.ok)throw Error(data.error||response.status);return data;}
function renderAssessments(s){
  const target=$('assessments');target.replaceChildren();
  const rows=[['Scientific campaign assessment',s.assessment],['Native process assessment · separate reference',s.native_assessment],['Independent terminal review',s.independent_assessment],['Monitored safety',s.monitored_safety]];
  for(const [title,a]of rows){if(!a)continue;const card=node('article',undefined,'assessment-card');card.append(node('h4',title),node('p',readable(a.status)));
    if(a.source)card.append(link('Exact assessment ↗',a.source));
    if('raw_inputs_match'in a)card.append(node('p',a.raw_inputs_match===true?'Declared input hashes match':a.raw_inputs_match===false?'Input binding failed':'Input binding not established here'));
    if(a.check_count!==undefined)card.append(node('p',`${a.check_count} recorded checks · ${a.checks_passed?'all passed':'not all passing / not assessed'}`));
    const dl=node('dl');for(const [key,value]of Object.entries(a.flags||{})){dl.append(node('dt',readable(key)),node('dd',String(value)));}card.append(dl);
    if(a.reported_error)card.append(node('p',a.reported_error));if(a.scope)card.append(node('p',a.scope,'caption'));target.append(card);
  }
}
function decisionDetail(s){
  const rows=s.decisions;const chosen=rows.find(d=>d.index===selectedDecision)||rows.at(-1);$('decision-detail').hidden=!chosen;if(!chosen)return;
  selectedDecision=chosen.index;
  text('action-name',chosen.action?readable(chosen.action.action||chosen.action.tool||chosen.action.type||JSON.stringify(chosen.action)):'Decision in flight · no action released');
  text('explanation',chosen.released_explanation??'The model has not released an explanation for this decision.');
  text('action-json',JSON.stringify(chosen.action,null,2));text('response-json',JSON.stringify(chosen.response,null,2));
  $('decision-source').href=receipt(chosen.source);
  for(const b of $('decision-list').children)b.classList.toggle('active',Number(b.dataset.index)===chosen.index);
}
function render(s){
  const app=s.application;latest=s;$('mission').hidden=false;$('error').hidden=true;
  for(const key of ['domain','title','question','objective','decision','consequence','missing'])text(key,app[key]);
  text('budget-contract',app.budget);text('reported-state',readable(s.reported_status));$('paper').textContent=app.source.title+' ↗';$('paper').href=app.source.url;
  const evidence=s.evidence;
  if(evidence?.budget){const b=evidence.budget;const total=b.total??b.acquisition_budget??b.limit;const spent=b.committed??b.spent_from_completed_responses??b.spent;text('cost',`${spent??'?'} / ${total??(app.kind==='cfps'?8:'?')}`);text('cost-scope',app.kind==='cfps'?'Historical source acquisition credits · not new reactions':'Committed physical trials · source-bound endpoints');}
  else{text('cost','Not recorded');text('cost-scope',app.kind==='planned'?'Application not implemented':'Waiting for recorded budget');}
  text('conclusion',evidence?.final?readable(evidence.final.kind||evidence.final.action||'Recorded final decision'):'No finalized conclusion');
  const trials=$('trial-table');trials.replaceChildren();trials.hidden=app.kind!=='materials';
  if(app.kind==='materials'&&evidence.trials.length){const table=node('table');const h=node('tr');for(const label of ['Actual trial','Acquired mass · g','Source energy · J','Score · J/kg'])h.append(node('th',label));table.append(h);for(const t of evidence.trials){const tr=node('tr');const m=t.measurement;for(const value of [t.candidate+' · '+readable(t.status),m?format(m.mass_kg*1000):'Not acquired',m?format(m.energy_J):'Not acquired',m?format(m.score_J_per_kg):'Not acquired'])tr.append(node('td',value));table.append(tr);}trials.append(node('h4','Model-selected published-record campaign'),table,node('p','Published absorption endpoints gated by actual handling and weighing. This campaign uses a reference motor controller. The room below is a separate native reference run.','caption'),link('Trial source receipt ↗',evidence.source));}
  const view=app.views[0];$('room').hidden=!view;$('open-room').hidden=!view;$('assay').hidden=app.kind!=='cfps';$('planned').hidden=app.kind!=='planned';
  if(view){if($('room').getAttribute('src')!==view.url)$('room').src=view.url;$('open-room').href=view.url;text('scene-scope',view.scope);text('scene-heading','Full native laboratory · reference evidence');}
  else{text('scene-scope',app.kind==='cfps'?'Actual released source acquisitions. No physical reaction or plate motion is inferred from this campaign.':'Researched extension; no execution exists.');text('scene-heading',app.kind==='cfps'?'Acquired target-lysate evidence':'Next scientific application');}
  const assay=$('assay');assay.replaceChildren();
  if(app.kind==='cfps'){
    assay.append(node('h4','Target observations available to the agent'));
    if(!evidence.acquired.length)assay.append(node('p','No recipe observations in the latest saved public projection. See actual tool responses for any just-completed acquisition.','empty'));
    else{const table=node('table');const head=node('tr');for(const x of ['Context','Recipe','Reported / rejected wells','Matched controls'])head.append(node('th',x));table.append(head);for(const row of evidence.acquired){const tr=node('tr');for(const value of [row.context,row.recipe_id,`${row.reported_wells} / ${row.rejected_or_unreported_wells}`,row.controls_acquired?'acquired':'missing'])tr.append(node('td',value));table.append(tr);}assay.append(table);}
    assay.append(node('p','Technical source wells are not independent new lysate preparations. The target table is the latest saved released observation; the action ledger retains any newer response.','caption'));
  }
  const observations=s.native_reference_observations||[];$('reference').hidden=!observations.length;$('native-observations').replaceChildren();
  for(const row of observations){const e=row.event,card=node('div',undefined,'observation');card.append(node('span',`World ${row.world} · step ${e.step}`));card.append(node('strong',e.outcome==='mass'?format(e.mass_kg*1000)+' g':readable(e.outcome)));card.append(link('Recorded event ↗',row.source));$('native-observations').append(card);}
  text('decision-count',`${s.decisions.length} recorded`);const list=$('decision-list');list.replaceChildren();
  for(const d of s.decisions){const b=node('button',`${d.index+1} · ${readable(d.status)}`);b.dataset.index=d.index;b.type='button';b.addEventListener('click',()=>{selectedDecision=d.index;decisionDetail(latest);});list.append(b);}
  if(!s.decisions.length)list.append(node('p',app.kind==='planned'?'No implementation or decisions.':'No model decision recorded.','empty'));decisionDetail(s);renderAssessments(s);
  const providers=$('providers');providers.replaceChildren();for(const p of app.providers){const a=node('article');a.append(node('h4',p.name),node('p',p.scope));providers.append(a);}if(!app.providers.length)providers.append(node('p','No measurement provider implemented.','caption'));
  const receipts=$('receipts');receipts.replaceChildren();for(const r of s.reports){const p=node('p');p.append(link(r.path+' ↗',r),node('br'),node('span',`SHA256 ${r.sha256} · sampled age ${Math.round(r.age_s)} s`));receipts.append(p);}for(const p of s.unavailable_reports)receipts.append(node('p','Not recorded: '+p));
  text('refresh-status','Records sampled '+new Date(s.sampled_at_s*1000).toLocaleTimeString()+' · no liveness inference');
}
async function refresh(){const mine=++generation;try{const s=await get('/api/state?'+new URLSearchParams({application:current}));if(mine===generation)render(s);}catch(error){if(mine===generation){text('error','Evidence unavailable: '+error.message);$('error').hidden=false;text('refresh-status','Read failed · displayed records may be stale');}}}
async function select(id){current=id;selectedDecision=null;$('mission').hidden=true;for(const b of $('missions').children)b.classList.toggle('active',b.dataset.id===id);const url=new URL(location.href);url.searchParams.set('application',id);history.replaceState(null,'',url);await refresh();}
async function boot(){try{catalog=await get('/api/catalog');for(const app of catalog.applications){const b=node('button');b.type='button';b.dataset.id=app.id;b.append(node('span',app.domain),node('strong',app.title));b.addEventListener('click',()=>select(app.id));$('missions').append(b);}const id=new URLSearchParams(location.search).get('application');await select(catalog.applications.some(a=>a.id===id)?id:catalog.applications[0].id);setInterval(refresh,15000);}catch(error){text('error',error.message);$('error').hidden=false;}}
boot();
