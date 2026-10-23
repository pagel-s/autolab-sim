import {evidenceUrl,commandLabel,nodeLabel,publicReadings,graphLayout,graphStates,outcome,sceneMode,latestPublicObservation} from '/program-evidence.js';
import {ProgramScene} from '/program-scene.js';
const el=id=>document.getElementById(id),params=new URLSearchParams(location.search),scene=new ProgramScene(el('stage'));
let run=params.get('run')||'native-quantized-program-campaign-001',phase=params.get('phase')||null,world=Number(params.get('world')||0),view=null,sequence=0,busy=false,sceneKey='',robotKey='',history=null,historyKey='',playing=null,posePinned=false,material=null,materialView=false,imageUrl=null,imageSequence=0,selectedNode=null,journalThrough=null;
if(!Number.isInteger(world)||world<0||world>3)world=0;
const text=(id,value)=>el(id).textContent=value;
function note(message){text('error',message||'');el('error').hidden=!message;}
function source(id,path,sha){el(id).hidden=!path;if(path)el(id).href=evidenceUrl(path,sha);else el(id).removeAttribute('href');}
function share(){historyReplace();}
function historyReplace(){const q=new URLSearchParams({run,world:String(world)});if(phase)q.set('phase',phase);globalThis.history.replaceState(null,'','/?'+q);}
async function api(route,extra={}){const q=new URLSearchParams({run,world:String(world),...(phase?{phase}:{}),...extra});const r=await fetch('/api/'+route+'?'+q,{cache:'no-store'}),data=await r.json();if(!r.ok)throw Error(data.error||'Evidence request failed');return data;}
function options(id,rows,value){const select=el(id);if(JSON.stringify([...select.options].map(a=>[a.value,a.textContent]))!==JSON.stringify(rows)){select.replaceChildren(...rows.map(([v,t])=>new Option(t,v)));}select.value=value;}
function halt(){if(playing)clearInterval(playing);playing=null;text('play','Play recorded poses');}
function reset(){halt();view=null;history=null;posePinned=false;material=null;materialView=false;sceneKey='';robotKey='';historyKey='';selectedNode=null;journalThrough=null;el('sceneLoading').hidden=false;el('stage').classList.add('is-loading');el('materialControls').hidden=true;el('materialReadouts').hidden=true;el('playback').hidden=true;el('materialMode').disabled=true;hideImage();}
function hideImage(){++imageSequence;el('camera').hidden=true;el('camera').removeAttribute('src');if(imageUrl){URL.revokeObjectURL(imageUrl);imageUrl=null;}el('cameraEmpty').hidden=false;}
async function camera(record,label){
 if(!record){hideImage();text('cameraClock','Not captured');return;}
 const path=record.path||record.image,sha=record.sha256||record.image_sha256,token=++imageSequence;
 try{const response=await fetch(evidenceUrl(path,sha),{cache:'no-store'});if(!response.ok)throw Error(response.status===409?'Camera advanced; waiting for a matching metadata sample.':'Native image unavailable');const raw=await response.arrayBuffer();const actual=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',raw)),v=>v.toString(16).padStart(2,'0')).join('');if(actual!==sha)throw Error('Native image digest differs from the selected capture');if(token!==imageSequence)return;
  const url=URL.createObjectURL(new Blob([raw],{type:'image/png'}));if(imageUrl)URL.revokeObjectURL(imageUrl);imageUrl=url;el('camera').onload=()=>{if(token===imageSequence){el('camera').hidden=false;el('cameraEmpty').hidden=true;text('cameraClock',label);}};el('camera').src=url;
 }catch(e){if(token===imageSequence){el('camera').hidden=true;el('cameraEmpty').hidden=false;text('cameraEmpty',e.message);text('cameraClock','Capture unavailable');}}
}
function renderWorlds(){
 el('worlds').replaceChildren(...view.worlds.map(w=>{const b=document.createElement('button'),e=outcome(w.terminal_evaluation);b.className='world-tile';b.dataset.selected=w.id===world;b.dataset.tone=e.tone;b.setAttribute('aria-pressed',String(w.id===world));
  for(const [tag,value]of [['span','LAB '+(w.id+1)+' · '+(w.layout.includes('distributed')?'DISTRIBUTED':'COMPACT')],['strong',w.architecture?.type==='bcc'?'BCC lattice':w.architecture?.type==='schwarz_p'?'Schwarz-P structure':'Configured specimen'],['small',w.pose_observed?'Native pose observed':'No native pose yet'],['small',w.terminal_evaluation?e.operation+' · '+e.science:'Not scored']]){const a=document.createElement(tag);if(tag==='span')a.className='eyebrow';a.textContent=value;b.append(a);}b.onclick=()=>{if(world!==w.id){world=w.id;refresh(true);}};return b;}));
}
function renderAgent(){
 const d=view.latest_decision,proof=view.request_assessment;
 text('controller',view.controller==='recorded_fixed_sequence'?(view.model||'Recorded model')+' · fixed procedure':view.controller==='reference'?'Reference scientific program':(view.model||'Local model')+' · shared program');
 const selected=d?.selected;
 text('agentAction',selected?.tool==='rehearse_program'?'Requested a fresh rehearsal':selected?.tool==='revise_program'?'Submitted a revised program':selected?.tool==='execute_final'?'Finalized the program':selected?.tool==='read_rehearsal_record'?'Inspected a rehearsal record':view.controller==='recorded_fixed_sequence'?'Recorded model procedure':'No model tool request recorded');
 text('rationale',d?.explanation||'No public explanation is attached to this execution. Inspect the source procedure and actual device results below.');
 const covered=proof?.bound_to_inputs&&proof.covered_decisions.includes(view.decision_index);
 text('requestProof',selected?JSON.stringify(selected)+(covered?' · '+proof.checks+' independent request-prefix checks; '+proof.completed_rehearsals_verified.length+' completed rehearsals verified.':' · No independent review currently binds this decision.'):'Physical execution and scientific outcomes are assessed separately from model authorship.');
 if(view.native_wire){const w=view.native_wire;text('requestProof',JSON.stringify(selected||{})+' · '+w.calls+' recorded native calls / '+w.generated_tokens+' generated tokens · wire consistency '+w.status+' · current model service '+(w.current_service_identity_verified?'verified':'not verified')+'. This transport review is not scientific qualification.');source('proofSource',w.artifact);text('proofSource','Inspect native request/reply ↗');}
 else {source('proofSource',proof?.artifact);text('proofSource','Independent prefix assessment ↗');}
 if(view.campaign_assessment){const a=view.campaign_assessment;text('requestProof',el('requestProof').textContent+' Independent whole-campaign assessment: '+a.status+(a.bound_to_inputs?' · exact inputs bound.':' · input binding failed.'));source('proofSource',a.artifact);text('proofSource','Independent campaign assessment ↗');}
 source('requestSource',d?view.source.replace(/[^/]+$/,'agent.json'):null);
 text('programKind',view.controller==='recorded_fixed_sequence'?'Recorded fixed procedure. This graph is a visual projection of its original command sequence; it contains no conditional reasoning.':'Authored commands and branches. Colour shows recorded device results, not predicted success.');
}
function renderQueue(){
 const items=view.queue||[];text('queueTitle',items.length?'Owned execution dependencies':'Recorded execution');
 el('queue').replaceChildren(...items.map(row=>{const li=document.createElement('li'),title=document.createElement('strong'),status=document.createElement('small');li.dataset.active=!!row.active_worker?.verified;title.textContent=row.name;
  status.textContent=(row.reported_status||'No saved progress')+' · '+(row.owned_processes_verified?'owner identities verified':'no verified live owner');li.append(title,status);
  if(row.active_worker){const s=document.createElement('small');s.textContent=row.active_worker.case+' · '+(row.active_worker.verified?'native worker identity verified':'worker not verified')+(row.active_worker.steps!==undefined?' · recorded step '+row.active_worker.steps:'');li.append(s);}return li;}));
 if(!items.length){const li=document.createElement('li');li.textContent='No live owner is verified for this recorded execution.';el('queue').append(li);}
}
function renderMeasurements(){
 const observation=latestPublicObservation(view.journal,journalThrough??Infinity),r=publicReadings(observation);
 text('measurementClock',observation?'Released boundary '+observation.revision+' · journal clock':'No released observation boundary');
 text('mass',r.mass?(r.mass.value*1000).toFixed(3)+' g':'Not observed');text('massState',r.mass?(r.mass.current?'Operationally current':'Stale or freshness unavailable'):'No balance observation released');
 text('support',r.support?r.support.value.toFixed(5)+' N':'Not observed');text('supportState',r.support?(r.support.current?'Current support revision':'Stale or freshness unavailable'):'No support observation released');
 text('score',r.measuredScore===null?'Not available':r.measuredScore.toFixed(4)+' J/kg');
 const terminal=view.worlds[world].terminal_evaluation,e=outcome(terminal);text('operation',e.operation);text('science',e.science);el('science').dataset.tone=e.tone;
 const contact=view.monitored_contact;text('contact',contact?contact.peak_N.toFixed(3)+' N / '+contact.threshold_N+' N limit':'Not observed');
 text('outcomeNote',view.assessment?.bound_to_inputs?'Independent assessment across four worlds: '+view.assessment.valid+' valid · '+view.assessment.invalid+' invalid · '+view.assessment.unscored+' unscored. Outcome cards describe the terminal episode, separately from the journal event selected above. Contact monitoring covers robot/workstation force only.':'No independently bound scientific outcome is inferred from a queued request or a current reading.');
 source('resultSource',view.assessment?.artifact);source('journalSource',view.journal_source);source('programSource',view.program_source);
 const rows=view.journal?.nodes||[];el('journalFrame').max=rows.length-1;el('journalFrame').value=journalThrough??rows.length-1;el('journalFrame').disabled=!rows.length;
 const row=rows.filter(a=>a.index<=(journalThrough??Infinity)).at(-1);text('journalClock',row?'Event '+(row.index+1)+' / '+rows.length+' · '+row.node+' · '+row.status+'. Journal, robot and camera clocks are separate.':'No program event has been observed.');
}
function svgNode(tag,attrs){const a=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const[k,v]of Object.entries(attrs))a.setAttribute(k,v);return a;}
function renderGraph(){
 const layout=graphLayout(view.program),states=graphStates(view.journal,journalThrough??Infinity),svg=svgNode('svg',{viewBox:`0 0 ${layout.width} ${layout.height}`,role:'group','aria-label':'Authored program with actual event states'}),lookup=new Map(layout.nodes.map(n=>[n.id,n]));
 for(const edge of layout.edges){const a=lookup.get(edge.from),b=lookup.get(edge.to);let path;if(b.y>a.y)path=`M ${a.x} ${a.y+27} C ${a.x} ${a.y+57} ${b.x} ${b.y-57} ${b.x} ${b.y-27}`;else{const x=Math.min(a.x,b.x)-145;path=`M ${a.x-125} ${a.y} C ${x} ${a.y} ${x} ${b.y} ${b.x-125} ${b.y}`;}svg.append(svgNode('path',{d:path,class:'graph-edge'}));if(edge.label){const t=svgNode('text',{x:(a.x+b.x)/2+7,y:(a.y+b.y)/2,class:'graph-edge-label'});t.textContent=edge.label;svg.append(t);}}
 for(const n of layout.nodes){const state=states.get(n.id),g=svgNode('g',{class:'graph-node',tabindex:0,role:'button','aria-label':n.id+': '+nodeLabel(n.node),'data-selected':n.id===selectedNode,'data-status':state?.status||'authored'}),two=layout.nodes.some(a=>a.id!==n.id&&a.y===n.y),width=two?290:490;
  g.append(svgNode('rect',{x:n.x-width/2,y:n.y-29,width,height:58,rx:n.node.kind==='branch'?19:8}));
  const title=svgNode('text',{x:n.x,y:n.y-3,'text-anchor':'middle'});const label=nodeLabel(n.node);title.textContent=label.length>(two?22:38)?label.slice(0,two?21:37)+'…':label;g.append(title);
  const subtitle=svgNode('text',{x:n.x,y:n.y+18,'text-anchor':'middle',class:'node-subtitle'});subtitle.textContent=n.id+' · '+(state?.status||'authored');g.append(subtitle);
  const tip=svgNode('title',{});tip.textContent=JSON.stringify(n.node,null,2);g.append(tip);const select=()=>{selectedNode=n.id;renderGraph();renderNode();};g.onclick=select;g.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();select();}};svg.append(g);
 }
 const scroll=el('graph').scrollTop;el('graph').replaceChildren(svg);el('graph').scrollTop=scroll;text('programStats',Object.keys(view.program.nodes).length+' nodes · '+Object.values(view.program.nodes).filter(n=>n.kind==='branch').length+' branches');
}
function renderNode(){
 const id=selectedNode,node=view.program.nodes[id],box=el('nodeDetails');if(!node){box.replaceChildren();const a=document.createElement('strong');a.textContent='Choose a command or branch';box.append(a);return;}
  const state=graphStates(view.journal,journalThrough??Infinity).get(id),title=document.createElement('strong'),p=document.createElement('p'),pre=document.createElement('pre');title.textContent=id+' · '+nodeLabel(node);const result=state?.row.next_observation?.observations?.filter(e=>e.type==='command_result').at(-1);p.textContent=state?'Recorded event '+(state.row.index+1)+' · '+state.status+(result?.reason?' · '+result.reason:'')+(state.row.branch!==undefined?' · branch '+state.row.branch:''):'Authored node; no execution event has been observed at this journal position.';pre.textContent=JSON.stringify(state?{authored:node,recorded:state.row}:node,null,2);box.replaceChildren(title,p,pre);
}
function pose(p,index=null){scene.setPose(p);text('poseClock','Actual native pose · step '+p.step+(p.trajectory_index!==undefined?' · trajectory record '+(p.trajectory_index+1):''));text('viewClock',index===null?'Latest recorded sample · age '+view.pose.age_s.toFixed(1)+' s. Device and camera clocks are separate.':'Recorded pose '+(index+1)+' / '+history.frames.length+' · discrete samples, no interpolation.');if(index!==null)text('sampleIndex',(index+1)+' / '+history.frames.length);}
async function loadHistory(token){
 const key=run+'/'+phase+'/'+world;if(!view.replay_available||historyKey===key)return;historyKey=key;
 try{const data=await api('trajectory');if(token!==sequence)return;history=data;el('playback').hidden=!data.frames.length;el('poseFrame').max=data.frames.length-1;el('poseFrame').value=data.frames.length-1;text('sampleIndex',data.frames.length+' exact poses');}catch(e){if(token===sequence){historyKey='';note('Pose replay unavailable: '+e.message);}}
}
async function refresh(changed=false){
 if(busy&&!changed)return;const token=changed?++sequence:sequence;if(changed)reset();busy=true;
 try{const data=await api('state');if(token!==sequence)return;view=data;phase=data.selected_phase;share();
  options('phase',view.phases.map(p=>[p.name,p.name+' · '+(p.role||p.status||'physical phase')]),phase);text('connection','Observer online');text('sceneMode',sceneMode(view));text('sceneDescription',(view.worlds[world].layout.includes('distributed')?'Distributed':'Compact')+' · 12 × 10 m furnished room · '+(world+1)+' of 4 independent worlds');renderWorlds();renderAgent();renderQueue();renderGraph();renderNode();renderMeasurements();
  const key=run+'/'+world;if(sceneKey!==key){const configured=await api('scene');if(token!==sequence)return;scene.setScene(configured);sceneKey=key;el('sceneLoading').hidden=true;el('stage').classList.remove('is-loading');}
  if(view.robot_configuration&&robotKey!==key+'/'+phase){const geometry=await api('robot');if(token!==sequence)return;scene.setRobot(geometry);robotKey=key+'/'+phase;}
  if(!materialView&&!playing){if(posePinned&&history){pose(history.frames[+el('poseFrame').value],+el('poseFrame').value);text('sceneMode','Recorded native poses');}else if(view.pose)pose(view.pose.sample);else{text('poseClock','Robot pose: not observed');text('viewClock','Configured geometry only. No robot motion or measurement is inferred.');}camera(view.native_image,view.native_image?'Native capture · step '+view.native_image.step+' · '+view.native_image.age_s.toFixed(1)+' s old':'Not captured');}
  if(materialView)text('sceneMode','Recorded native mesh + actuator');else if(playing||posePinned)text('sceneMode','Recorded native poses');
  el('materialMode').disabled=!view.jobs.length;options('job',view.jobs.map(j=>[j.id,j.id+' · recorded']),el('job').value||view.jobs[0]?.id);await loadHistory(token);note(null);
 }catch(e){if(token===sequence){text('connection','Evidence unavailable');note(e.message+' The observer retains its last rendered state; this does not establish process exit.');}}
 finally{if(token===sequence)busy=false;}
}
async function materialMode(){halt();const token=sequence,job=el('job').value;try{const data=await api('instrument',{job});if(token!==sequence||el('job').value!==job)return;material=data;materialView=true;el('materialControls').hidden=false;el('materialReadouts').hidden=false;el('playback').hidden=true;el('materialFrame').max=data.frames.length-1;el('materialFrame').value=0;showMaterial();scene.focus('material');}catch(e){if(token===sequence)note(e.message);}}
function showMaterial(){if(!material)return;const i=+el('materialFrame').value,f=material.frames[i];scene.setMaterial(material,f);text('sceneMode','Recorded native mesh + actuator');text('poseClock','Robot hidden · instrument snapshot '+(i+1)+' / '+material.frames.length);text('viewClock','Native step '+f.step+' · solver '+f.provider_time_s.toFixed(3)+' s · no interpolation');text('materialForce',f.force_N.toFixed(4)+' N');text('materialHeight',(f.height_m*1000).toFixed(3)+' mm');text('materialEnergy',f.energy_J.toExponential(3)+' J');camera(f,'Matching native instrument capture · step '+f.step);}
function leaveMaterial(kind){halt();posePinned=false;materialView=false;scene.clearMaterial();el('materialControls').hidden=true;el('materialReadouts').hidden=true;el('playback').hidden=!history?.frames.length;if(view?.pose)pose(view.pose.sample);if(view){text('sceneMode',sceneMode(view));camera(view.native_image,'Native capture · step '+(view.native_image?.step??'not observed'));}scene.focus(kind);}
el('walls').onchange=()=>scene.setWalls(el('walls').checked);el('roomFocus').onclick=()=>leaveMaterial('room');el('instrumentFocus').onclick=()=>leaveMaterial('instrument');el('materialMode').onclick=materialMode;el('materialFrame').oninput=showMaterial;el('job').onchange=materialMode;
el('poseFrame').oninput=()=>{halt();if(history){posePinned=true;materialView=false;text('sceneMode','Recorded native poses');pose(history.frames[+el('poseFrame').value],+el('poseFrame').value);}};
el('play').onclick=()=>{if(playing){halt();return;}if(!history?.frames.length)return;posePinned=true;materialView=false;text('sceneMode','Recorded native poses');if(+el('poseFrame').value===history.frames.length-1)el('poseFrame').value=0;text('play','Pause recorded poses');pose(history.frames[+el('poseFrame').value],+el('poseFrame').value);playing=setInterval(()=>{const i=Math.min(+el('poseFrame').value+1,history.frames.length-1);el('poseFrame').value=i;pose(history.frames[i],i);if(i>=history.frames.length-1)halt();},120);};
el('journalFrame').oninput=()=>{journalThrough=+el('journalFrame').value;renderGraph();renderNode();renderMeasurements();};el('refresh').onclick=()=>refresh();el('run').onchange=()=>{run=el('run').value;phase=null;refresh(true);};el('phase').onchange=()=>{phase=el('phase').value;refresh(true);};
async function start(){try{const r=await fetch('/api/catalog',{cache:'no-store'}),data=await r.json();if(!r.ok)throw Error(data.error||'Catalog unavailable');options('run',data.runs.map(a=>[a.id,a.id+(a.kind==='recorded_fixed_sequence'?' · recorded':'' )]),run);if(!data.runs.some(a=>a.id===run))throw Error('Requested execution is not in the evidence catalog');await refresh(true);setInterval(()=>{if(!document.hidden)refresh();},4000);}catch(e){note(e.message);text('connection','Unavailable');}}
start();
