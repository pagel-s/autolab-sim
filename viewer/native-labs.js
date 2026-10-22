/* Human observer only: native simulator evidence is never an agent input. */
const nativeStyle=document.createElement('link');nativeStyle.rel='stylesheet';nativeStyle.href='/native-labs.css';document.head.append(nativeStyle);
$('nativeWorlds').after($('nativeOperatorPanel'),$('nativeTrajectoryPanel'));
$('nativeTrajectoryPanel').querySelector('p.muted').textContent='Actual sampled positions. The cameras above remain their latest captured frames; they do not replay with this slider.';
let nativeBusy=false,nativeSelectionFixed=false,nativeRenderedRun='',nativeCards=new Map();
function nativeText(tag,text,className){const e=document.createElement(tag);e.textContent=text;if(className)e.className=className;return e;}
const nativeFocusLabel=nativeText('label','Camera view '),nativeFocus=document.createElement('select');
nativeFocus.id='nativeWorldFocus';nativeFocus.setAttribute('aria-label','Camera world focus');nativeFocusLabel.append(nativeFocus);$('nativeSummary').after(nativeFocusLabel);
function applyNativeFocus(){
 $('nativeWorlds').dataset.focus=nativeFocus.value;
 for(const [id,card] of nativeCards)card.element.hidden=nativeFocus.value!=='all'&&nativeFocus.value!==String(id);
}
nativeFocus.onchange=applyNativeFocus;
const nativeSpatialLink=nativeText('a','Inspect 3D compression · separate process qualification');nativeSpatialLink.href='/spatial.html?run=spatial-compression-qualification-002%2Fbaseline';
nativeSpatialLink.className='spatial-evidence-link';nativeFocusLabel.after(nativeSpatialLink);
const nativeStretchLinks=nativeText('div','','stretch-evidence-links');
nativeStretchLinks.append(nativeText('span','Environment & physics evidence','label'));
for(const [label,path] of [
 ['Orbit the native room · recorded geometry + instrument states','/room.html?bundle=native-room-observer-003'],
 ['Full rooms + 3D compression · completed run','/?view=nativeLabs&native=reports%2Fnative-room-spatial-workflow-001%2Fsession%2Fphysical'],
 ['Spatial solid · orbit numerical replay','/spatial.html?run=spatial-compression-qualification-002%2Fmesh-refined'],
 ['BCC lattice · qualified numerical replay','/spatial.html?run=architected-spatial-process-011%2Fbatch%2Fjob-0'],
 ['Schwarz-P · qualified numerical replay','/spatial.html?run=architected-spatial-process-011%2Fbatch%2Fjob-1'],
 ['Architected rooms · completed workflow','/?view=nativeLabs&native=reports%2Fnative-room-spatial-architected-002%2Fsession%2Fphysical'],
 ['Detailed native frame · completed workflow','/?view=nativeLabs&native=reports%2Fnative-room-spatial-detailed-001%2Fsession%2Fphysical'],
 ['Distributed room · inspect qualification','/?view=nativeLabs&native=reports%2Fnative-room-spatial-variant-distributed-001%2Fsession%2Fphysical'],
 ['Four rooms · heterogeneous workflow qualification','/?view=nativeLabs&native=reports%2Fnative-room-spatial-heterogeneous-001%2Fsession%2Fphysical']
]){const link=nativeText('a',label);link.href=path;nativeStretchLinks.append(link);}
$('nativeSelect').before(nativeStretchLinks);
const nativePlanningDetails=document.createElement('details'),nativePlanningRationale=nativeText('p','','caption'),nativePlanningLink=nativeText('a','Original model reply, input and costs');
nativePlanningDetails.className='planning-rationale';nativePlanningDetails.hidden=true;
nativePlanningLink.target='_blank';nativePlanningLink.rel='noopener';
nativePlanningDetails.append(nativeText('summary','Recorded model rationale · unverified statement'),nativePlanningRationale,nativePlanningLink);
$('nativeDecision').after(nativePlanningDetails);
function nativeCard(id){
 const card=nativeText('article','','card'),phase=nativeText('h3','Initializing'),layout=nativeText('p','','caption'),img=document.createElement('img'),caption=nativeText('p','','caption');
 img.alt='Actual native simulator camera, world '+id;img.decoding='async';
 const cameraLabel=nativeText('label','Inspect camera '),cameraChoice=document.createElement('select');
 cameraLabel.className='native-camera-choice';cameraLabel.hidden=true;cameraChoice.setAttribute('aria-label','World '+id+' camera view');
 option(cameraChoice,'Room overview','room');cameraLabel.append(cameraChoice);
 cameraChoice.onchange=()=>{if(card.refreshCamera)card.refreshCamera();};
 const metrics=nativeText('div','','stats'),values=[];
 for(const label of ['Mass','Science','Workstation contact']){const m=nativeText('div',label,'stat'),v=nativeText('b','Not assessed');m.append(v);metrics.append(m);values.push(v);}
 const lineage=nativeText('p','','caption'),acquisition=nativeText('p','','caption'),consequence=nativeText('p','','caption'),loading=nativeText('p','','caption'),contactCoverage=nativeText('p','','caption'),agent=nativeText('p','','caption'),milestones=nativeText('div','','milestones'),chips=[];
 const rangeDetails=document.createElement('details'),rangeCanvas=document.createElement('canvas'),rangeCaption=nativeText('p','','caption');rangeDetails.hidden=true;rangeDetails.open=true;rangeCanvas.width=420;rangeCanvas.height=300;rangeCanvas.style.width='100%';rangeCanvas.style.height='auto';rangeCanvas.setAttribute('aria-label','Actual native horizontal range returns, world '+id);
 rangeDetails.append(nativeText('summary','Native range sensing and route recovery'),rangeCanvas,rangeCaption);
 const initialViews=document.createElement('details'),initialGrid=nativeText('div','','camera-inputs');initialViews.hidden=true;
 initialViews.append(nativeText('summary','Initial native loading views'),nativeText('p','Recorded instrument views. Their existence does not mean a model used them.','caption'),initialGrid);
 const visual=document.createElement('details'),visualGrid=nativeText('div','','camera-inputs');visual.append(nativeText('summary','Recorded agent camera inputs'),visualGrid);visual.hidden=true;
 const spatialViews=document.createElement('details'),spatialGrid=nativeText('div','','camera-inputs');spatialViews.hidden=true;
 spatialViews.append(nativeText('summary','Actual compression instrument views'),nativeText('p','Native simulator camera showing the online-computed solver mesh and actuator. Rigid handling and the deformable process are separate representations. Captured views alone do not qualify the workflow.','caption'),spatialGrid);
 const processOrbit=nativeText('a','Orbit this actual instrument job in 3D ↗');processOrbit.hidden=true;
 for(let i=0;i<6;i++){const chip=nativeText('span','','milestone');chips.push(chip);milestones.append(chip);}
 const episodes=nativeText('div','','episode-history');episodes.hidden=true;
 const decisions=document.createElement('details'),decisionRows=nativeText('div','','decision-trail'),decisionTitle=nativeText('summary','Model decision trail');
 decisions.append(decisionTitle,decisionRows);decisions.hidden=true;
 const details=document.createElement('details'),trace=nativeText('pre','');details.append(nativeText('summary','Command, trajectory and measurement evidence'),trace);
 const ledger=document.createElement('details'),ledgerRows=nativeText('ol','','evidence-ledger');
 ledger.append(nativeText('summary','Scientific evidence timeline'),nativeText('p','Recorded device events in execution order. A fresh reading can still be scientifically biased; final validity is assessed separately.','caption'),ledgerRows);
 card.append(nativeText('div','WORLD '+id,'label'),phase,layout,cameraLabel,img,caption,processOrbit,metrics,contactCoverage,lineage,acquisition,consequence,loading,rangeDetails,initialViews,agent,decisions,visual,milestones,spatialViews,ledger,episodes,details);
 $('nativeWorlds').append(card);return {element:card,phase,layout,img,caption,cameraLabel,cameraChoice,processOrbit,values,lineage,acquisition,consequence,loading,contactCoverage,rangeDetails,rangeCanvas,rangeCaption,initialViews,initialGrid,agent,visual,visualGrid,spatialViews,spatialGrid,chips,trace,episodes,decisions,decisionRows,decisionTitle,ledger,ledgerRows};
}
function drawNativeRange(card,scan,events){
 card.rangeDetails.hidden=!scan;if(!scan)return;const ctx=card.rangeCanvas.getContext('2d'),cx=210,cy=150,scale=40;
 ctx.fillStyle='#172d35';ctx.fillRect(0,0,420,300);ctx.strokeStyle='#44636a';ctx.lineWidth=1;
 for(const radius of [1,2,3]){ctx.beginPath();ctx.arc(cx,cy,radius*scale,0,Math.PI*2);ctx.stroke();}
 const envelope=scan.robot_collision_envelope,radius=envelope?.rotation_radius_m??.55;
 ctx.setLineDash([4,4]);ctx.strokeStyle='#6caeff';ctx.beginPath();ctx.arc(cx,cy,radius*scale,0,Math.PI*2);ctx.stroke();ctx.setLineDash([]);
 if(envelope){const b=envelope.bounds_xy_m,[x,y,z,w]=envelope.root_pose_m_xyzw.slice(3),yaw=Math.atan2(2*(w*z+x*y),1-2*(y*y+z*z)),c=Math.cos(yaw),s=Math.sin(yaw);
  ctx.strokeStyle='#6caeff';ctx.lineWidth=2;ctx.beginPath();[[b[0],b[1]],[b[2],b[1]],[b[2],b[3]],[b[0],b[3]]].forEach(([px,py],i)=>{const q=[cx+(c*px-s*py)*scale,cy-(s*px+c*py)*scale];i?ctx.lineTo(...q):ctx.moveTo(...q);});ctx.closePath();ctx.stroke();
 }
 const xy=p=>[cx+(p[0]-scan.origin_m[0])*scale,cy-(p[1]-scan.origin_m[1])*scale];ctx.fillStyle='#f4bc79';
 for(const ray of scan.rays||[]){if(!ray.hit||!ray.hit.point_m?.every(Number.isFinite))continue;const p=xy(ray.hit.point_m);ctx.beginPath();ctx.arc(...p,2,0,Math.PI*2);ctx.fill();}
 const replans=events.filter(e=>e.outcome==='range_replanned'),latest=replans.at(-1);
 if(latest){ctx.strokeStyle='#8de1c1';ctx.lineWidth=2;ctx.beginPath();latest.waypoints_m.forEach((p,i)=>{const q=xy(p);i?ctx.lineTo(...q):ctx.moveTo(...q);});ctx.stroke();}
 ctx.fillStyle='#6caeff';ctx.beginPath();ctx.arc(cx,cy,5,0,Math.PI*2);ctx.fill();ctx.fillStyle='#d4e5e0';ctx.font='12px system-ui';ctx.fillText('3 m range · orange: actual returns',12,19);ctx.fillText(envelope?'Blue: measured self envelope / turn radius':'Blue: base / legacy 0.55 m disk proxy',12,268);ctx.fillText('Green: last planned route; execution assessed separately',12,286);
 card.rangeCaption.textContent='Recorded PhysX range scan '+scan.scan_id+' · physics step '+scan.step+' · '+replans.length+' online route revision(s). '+(envelope?'Self-collider envelope from '+envelope.body_poses_m_xyzw.length+' actual link poses; enclosing rotation radius '+radius.toFixed(3)+' m. ':'')+'Ideal horizontal plane at 0.38 m, exact odometry; no camera perception or moving-object tracking. A planned route is not proof it was executed.';
}
async function pollNativeLabs(){
 if(document.getElementById('nativeLabs').classList.contains('hidden')||nativeBusy)return;
 nativeBusy=true;
 try{
  const data=await request('/api/native-labs'),select=$('nativeSelect'),prior=select.value;
  const signature=data.runs.map(r=>r.id+'|'+r.status).join('\n');
  if(select.dataset.signature!==signature){select.replaceChildren();for(const r of data.runs)option(select,r.name+' · '+r.status,r.id);select.dataset.signature=signature;}
  const requested=new URLSearchParams(location.search).get('native');
  const requestedRun=data.runs.find(r=>r.id===requested||r.name===requested);
  if(requested&&!requestedRun&&!nativeSelectionFixed){
   select.value='';$('nativeStatus').textContent='Requested laboratory has no physical scene evidence yet';
   $('nativeSummary').textContent='Waiting for '+requested+'. Planning or a queued job is not a running laboratory.';
   $('nativeControl').textContent='Use the operator job status below to inspect planning, failure or queue state.';
   $('nativeWorlds').replaceChildren();nativeCards.clear();nativeRenderedRun='';
   $('nativeDecision').hidden=true;nativePlanningDetails.hidden=true;$('nativeAudit').textContent='No native qualification is available for this requested run.';return;
  }
  select.value=(!nativeSelectionFixed&&requestedRun)?requestedRun.id:(data.runs.some(r=>r.id===prior)?prior:(requestedRun?.id||data.runs.at(-1)?.id||''));
  if(requestedRun)nativeSelectionFixed=true;
  const run=data.runs.find(r=>r.id===select.value);if(!run){$('nativeStatus').textContent='No native laboratory evidence yet';return;}
  $('nativeStatus').textContent=(run.finalized?'Recorded · '+run.status:run.runtime?.both_processes_verified?'Matching coordinator + SDK processes verified · result unfinalized':'Unfinalized · a progress file does not prove the process is running')+
   ' · independent audit '+(run.independent_audit?.bound_to_qualification?run.independent_audit.status:run.campaign_audit?.bound_to_inputs?run.campaign_audit.status+' ('+run.campaign_audit.checks+' checks)':'not verified');
  const displaySteps=run.finalized?run.steps:(run.progress?.steps??run.steps);
  $('nativeSummary').textContent=`${run.num_envs??'?'} worlds · GPU dynamics ${run.gpu_dynamics_enabled===true?'enabled':run.gpu_dynamics_enabled===false?'disabled':'not recorded'} · ${displaySteps??'?'} physics steps`;
  if(!run.session_summary)$('nativeSummary').textContent+=` · ${run.scientific_plan||run.execution_mode==='public_scientific_control'?'custom experiment operations '+(run.operations_completed?'completed':'not completed / not assessed'):'complete workflow qualification '+(run.workflow_qualified?'passed':'not passed / not assessed')}`;
  if(run.session_summary)$('nativeSummary').textContent+=` · ${run.session_summary.episodes} closed episodes: ${run.session_summary.valid??'?'} valid, ${run.session_summary.invalid??'?'} invalid, ${run.session_summary.unscored??'?'} unscored · ${run.session_summary.resets.length} per-world resets`;
  if(run.process_provider==='recorded_compression')$('nativeSummary').textContent+=' · published compression replay with physical weighing; no simulated buckling/fracture';
  if(run.room)$('nativeSummary').textContent+=' · '+run.room.size_m.join(' × ')+' m furnished room · '+run.room.physical_route.length+' routed / '+run.room.workstations.length+' present workstations';
  if(run.room?.layout_configuration&&!run.room_layouts?.length)$('nativeSummary').textContent+=' · layout '+run.room.layout_configuration.id+' · '+run.room.layout_configuration.obstacles.length+' declared obstacle(s) · routes compiled from configuration geometry';
  if(run.room_layouts?.length)$('nativeSummary').textContent+=' · '+new Set(run.room_layouts).size+' distinct room layouts in this native batch';
  $('nativeControl').textContent=run.control||'Controller not initialized';
  $('nativeDecision').hidden=!run.model_rationale;
  $('nativeDecision').textContent=run.model_rationale?'Model decision · '+run.model_decision_stage+' · rehearsal '+(run.rehearsal_requested?'requested':'not requested')+
   '\nDisplayed run commands: '+(run.scientific_plan?.commands||[]).map(c=>c.action+(Number.isFinite(c.force_N)?' ('+c.force_N+' N)':'')).join(' → '):'';
  nativePlanningDetails.hidden=!run.model_rationale;nativePlanningRationale.textContent=run.model_rationale||'';
  nativePlanningLink.hidden=!run.model_planning_artifact;if(run.model_planning_artifact)nativePlanningLink.href='/'+run.model_planning_artifact;
  if(nativeRenderedRun!==run.id){$('nativeWorlds').replaceChildren();nativeCards.clear();nativeRenderedRun=run.id;
   nativeFocus.replaceChildren();option(nativeFocus,'All laboratories','all');for(const world of run.worlds||[])option(nativeFocus,'Focus laboratory '+world.id,String(world.id));
   nativeFocus.value='all';}
  for(const world of run.worlds||[]){
   const p=run.progress?.worlds?.find(x=>x.id===world.id),frame=run.frames.find(x=>x.world===world.id),events=world.events||[];
   if(!nativeCards.has(world.id))nativeCards.set(world.id,nativeCard(world.id));
   const card=nativeCards.get(world.id);
   card.layout.hidden=!world.room_layout_id;card.layout.textContent=world.room_layout_id?'Layout · '+({'materials-compact-room-v1':'Compact room','materials-distributed-room-v1':'Distributed room'}[world.room_layout_id]||world.room_layout_id):'';
   const spatialArtifact=events.filter(e=>e.outcome==='assay'&&e.result?.provider==='newton_spatial_neo_hookean_v1').at(-1)?.result.trace_artifact;
   const artifactTail=spatialArtifact?.split('/reports/').at(-1),spatialRun=artifactTail?.replace(/\/spatial-trace\.json$/,'');
   card.processOrbit.hidden=!spatialRun?.match(/^(?:native-room-spatial-[a-z0-9-]+|native-room-plan-campaign-[a-z0-9-]+\/(?:development-rehearsal|final-execution))\/session\/physical\/spatial-batches\/batch-[0-9]{3}\/job-[0-9]+$/);
   if(!card.processOrbit.hidden)card.processOrbit.href='/spatial.html?run='+encodeURIComponent(spatialRun);
   const processImages=[...(world.spatial_camera_records||[]),...(world.instrument_camera_records||[])],processSignature=processImages.map(c=>c.image_sha256).join('|');card.spatialViews.hidden=!processImages.length;
   const cameraKey=record=>record.view?record.view+'-'+record.frame:String(record.frame);
   card.cameraLabel.hidden=!processImages.length;
   if(card.spatialGrid.dataset.signature!==processSignature){card.spatialGrid.dataset.signature=processSignature;card.spatialGrid.replaceChildren();
    const choice=card.cameraChoice.value;card.cameraChoice.replaceChildren();option(card.cameraChoice,'Room overview','room');
    for(const record of processImages)option(card.cameraChoice,(record.view?record.view.replaceAll('_',' '):'Compression')+' · '+record.provider_time_s.toFixed(3)+' s · snapshot '+record.frame,cameraKey(record));
    card.cameraChoice.value=processImages.some(record=>cameraKey(record)===choice)?choice:'room';
    for(const record of processImages){const figure=document.createElement('figure'),picture=document.createElement('img');picture.src='/'+run.id+'/'+record.path;picture.alt='Actual native compression camera, world '+world.id+', solver snapshot '+record.frame;
     const caption=nativeText('figcaption',record.provider_time_s.toFixed(3)+' s solver cycle · native step '+record.step,'caption'),link=nativeText('a',' · raw applied mesh/actuator state');link.href='/'+run.id+'/'+record.state_path;link.target='_blank';link.rel='noopener';caption.append(link);figure.append(picture,caption);card.spatialGrid.append(figure);}}
   const recovery=events.filter(e=>e.outcome==='loading_recovery_completed').at(-1),recoveryStart=events.find(e=>e.outcome==='loading_recovery_started'&&e.attempt_id===recovery?.attempt_id);
   const placementRefusal=events.find(e=>e.outcome==='measurement_loading_pose_unverified');
   card.loading.hidden=!recovery&&!placementRefusal;
   if(recovery&&recoveryStart){const a=recoveryStart.sample_position_m,b=recovery.sample_position_m;
    card.loading.textContent='Actual physical regrasp · '+(Math.hypot(b[0]-a[0],b[1]-a[1])*1000).toFixed(1)+' mm lateral repositioning · loading revision '+recovery.revision+'. Earlier mass/assay observations were invalidated; grasp, lift and deposit checks remain active.';}
   else if(placementRefusal)card.loading.textContent='Initial loading was '+(placementRefusal.error_m*1000).toFixed(1)+' mm from the nominal position; a qualified measurement deposit was not recorded at that point.';
   const firstRevision=world.diagnostic_camera_records?.[0]?.revision,initialImages=(world.diagnostic_camera_records||[]).filter(r=>r.revision===firstRevision);
   card.initialViews.hidden=!initialImages.length;
   const initialSignature=initialImages.map(r=>r.image_sha256).join('|');
   if(card.initialGrid.dataset.signature!==initialSignature){card.initialGrid.dataset.signature=initialSignature;card.initialGrid.replaceChildren();
    for(const record of initialImages){const figure=document.createElement('figure'),image=document.createElement('img');image.src='/'+run.id+'/'+record.path;image.alt='Initial '+record.view+' loading view, world '+world.id;
     figure.append(image,nativeText('figcaption',record.view+' · revision '+record.revision+' · physics step '+record.step,'caption'));card.initialGrid.append(figure);}}
   const history=world.episode_history||[],historySignature=JSON.stringify(history);card.episodes.hidden=!history.length;
   if(card.episodes.dataset.signature!==historySignature){
    card.episodes.dataset.signature=historySignature;card.episodes.replaceChildren(nativeText('h4','Episode outcomes'));
    for(const episode of history){
     const outcome=episode.scientifically_valid===true?'Scientifically valid':episode.scientifically_valid===false?'Scientifically invalid':'Unscored';
     const row=nativeText('p',`Episode ${episode.epoch} · ${outcome} · reward ${episode.reward} · ${episode.commands} commands`,'caption');
     row.dataset.science=episode.scientifically_valid===true?'valid':episode.scientifically_valid===false?'invalid':'unscored';
     row.append(nativeText('span',episode.reason?' · '+episode.reason.replaceAll('_',' '):' · operations completed'));
     const link=nativeText('a',' · evidence');link.href='/'+episode.artifact;link.target='_blank';link.rel='noopener';row.append(link);card.episodes.append(row);
    }
    card.episodes.append(nativeText('p','Camera and current measurements above show the latest episode. A truncated episode is not a completed experiment.','caption'));
   }
   const phase=world.operations_completed?'Operations completed':world.terminal_evaluation?.truncated?'Episode ended · '+world.terminal_evaluation.status.replaceAll('_',' '):run.finalized?(world.status==='passed'?(run.requested_stage||'Recorded')+' stage passed':'Stage ended · '+run.status):(p?.command?.kind?.replaceAll('_',' ')||'Initializing');
   card.phase.textContent=phase;
   card.element.refreshCamera=()=>{
    const chosen=processImages.find(record=>cameraKey(record)===card.cameraChoice.value);
    card.img.hidden=!frame&&!chosen;
    if(chosen){
     const src='/'+run.id+'/'+chosen.path;if(card.img.getAttribute('src')!==src)card.img.src=src;
     card.img.alt='Actual native '+(chosen.view||'compression')+' camera, world '+world.id+', solver snapshot '+chosen.frame;
     card.caption.textContent='Recorded '+(chosen.view||'instrument')+' view · '+chosen.provider_time_s.toFixed(3)+' s solver cycle · native physics step '+chosen.step+'. Exact solved mesh applied in Isaac; separate rigid handling proxy. This is not a live control or a qualification result.';
    }else if(frame){
     const src='/'+frame.path+'?t='+frame.updated_s;if(card.img.getAttribute('src')!==src)card.img.src=src;
     card.img.alt='Actual native simulator camera, world '+world.id;
     card.caption.textContent='Recorded camera update: '+new Date(frame.updated_s*1000).toLocaleTimeString();
    }else card.caption.textContent='No camera captured. Commands and positions below are simulator evidence.';
   };
   card.element.refreshCamera();
   const masses=events.filter(e=>e.outcome==='mass'),mass=masses.at(-1)?.mass_kg;
   const lastMassIndex=events.findLastIndex(e=>e.outcome==='mass'),latestInvalidation=events.findLastIndex(e=>e.action==='weigh'||e.action==='withdraw'||e.outcome==='loading_recovery_started');
   const massCurrent=lastMassIndex>latestInvalidation;
   const metricValues=[Number.isFinite(mass)?(mass*1000).toFixed(3)+' g'+(massCurrent?'':' (stale)'):'Not acquired',world.scientific_evaluation?.scientifically_valid===true?'Valid':world.scientific_evaluation?.scientifically_valid===false?'Invalid':'Not scored',Number.isFinite(run.peak_workstation_contact_N?.[world.id])?run.peak_workstation_contact_N[world.id].toFixed(3)+' N peak':'Not assessed'];
   card.values.forEach((v,i)=>v.textContent=metricValues[i]);
   card.values[0].parentElement.dataset.state=Number.isFinite(mass)&&!massCurrent?'stale':'measured';
   card.values[1].parentElement.dataset.state=world.scientific_evaluation?.scientifically_valid===true?'valid':world.scientific_evaluation?.scientifically_valid===false?'invalid':'unscored';
   const peak=run.peak_workstation_contact_N?.[world.id],monitor=run.contact_monitoring,contactLimit=monitor?.threshold_N;
   card.values[2].parentElement.dataset.state=Number.isFinite(peak)&&Number.isFinite(contactLimit)?peak<=contactLimit?'valid':'invalid':'unscored';
   card.contactCoverage.textContent=Number.isFinite(contactLimit)?'Declared contact monitor: '+contactLimit+' N limit · '+(monitor.bodies?.length??'?')+' robot bodies against '+(monitor.partners?.length??'?')+' collider groups. '+(monitor.scope||'Other hazards are not assessed here.'):'Contact-monitor coverage or threshold not recorded. A peak reading alone does not establish safety.';
   card.lineage.hidden=masses.length<2;
   if(masses.length>1){const withdrawn=events.some(e=>e.action==='withdraw')&&masses.at(-1).revision>masses[0].revision;card.lineage.textContent='Initial '+(masses[0].mass_kg*1000).toFixed(3)+' g → '+(withdrawn?'fresh ':'repeat ')+(mass*1000).toFixed(3)+' g'+(withdrawn?' after physical support withdrawal.':'.');}
   const refusals=events.filter(e=>e.outcome==='measurement_quality_failed'),refusal=refusals.at(-1),quality=refusal?.quality||{};
   card.acquisition.hidden=!refusal;
   if(refusal){const span=quality.force_span_fraction,limit=quality.max_force_span_fraction;
    card.acquisition.textContent='Instrument refused a weighing operation'+(Number.isFinite(span)&&Number.isFinite(limit)&&span>limit?': force-window span '+(span*100).toFixed(2)+'% exceeded '+(limit*100).toFixed(2)+'% limit.': ' under the recorded acquisition checks.')+
     (masses.some(m=>m.step>refusal.step)?' A later stable reading was acquired.':' No later stable reading recorded.');}
   const initial=masses[0]?.mass_kg,corrected=masses.length>1&&masses.at(-1).revision>masses[0].revision;
   card.consequence.hidden=!(corrected&&initial>0&&mass/initial>1.001);
   if(!card.consequence.hidden)card.consequence.textContent='Scientific consequence: for the same assay energy, using the initial mass would inflate J/kg by '+((mass/initial-1)*100).toFixed(1)+'%. Calculated from the two recorded readings.';
   if(world.scientific_evaluation?.scientifically_valid===false){
    const evaluation=world.scientific_evaluation,assay=events.filter(e=>e.outcome==='assay').at(-1)?.result;
    const domain=assay?.within_declared_domain??assay?.within_declared_small_strain_domain;
    const reasons=[];if(Number.isFinite(evaluation.relative_mass_error))reasons.push('accepted mass error '+(evaluation.relative_mass_error*100).toFixed(1)+'%');
    if(domain===false)reasons.push('assay outside its declared numerical domain');
    card.consequence.hidden=false;card.consequence.textContent='Independent evaluator, human review: '+(reasons.join('; ')||'scientific validity failed')+'. This evaluator outcome was not supplied as device feedback.';
   }
   const decision=world.agent?.decisions?.at(-1);
   card.agent.hidden=!decision&&!run.specimen_ids?.[world.id];
   if(decision)card.agent.textContent='Actual model · observation '+decision.revision+' · '+decision.status+
    (decision.command?' · '+decision.command.action+(Number.isFinite(decision.command.force_N)?' ('+decision.command.force_N+' N)':''):'')+
    (decision.explanation?'\nPublic explanation: '+decision.explanation:'')+(decision.error?'\n'+decision.error:'');
   else if(run.specimen_ids?.[world.id])card.agent.textContent='Specimen '+run.specimen_ids[world.id];
   const decisionHistory=world.agent?.decisions||[],decisionSignature=JSON.stringify([decisionHistory,events.filter(e=>e.outcome==='operation_finished')]);
   card.decisions.hidden=!decisionHistory.length;
   if(card.decisionRows.dataset.signature!==decisionSignature){
    card.decisionRows.dataset.signature=decisionSignature;card.decisionRows.replaceChildren();
    card.decisionTitle.textContent='Model decision trail · '+decisionHistory.length+' attempted decisions';
    for(const d of decisionHistory){
     const result=events.find(e=>e.outcome==='operation_finished'&&e.attempt_id===`world-${world.id}-epoch-${world.epoch}-command-${d.command_number}`);
     const item=nativeText('div','','decision-event');item.dataset.outcome=result?.status||d.status;
     const command=d.command?d.command.action+(Number.isFinite(d.command.force_N)?' ('+d.command.force_N+' N)':''):'Inference '+d.status;
     item.append(nativeText('b',d.command_number+'. '+command),nativeText('p','Observation '+d.revision+' · '+(result?result.status+(result.reason?' · '+result.reason.replaceAll('_',' '):''):d.command?run.finalized?'Selected; no per-command outcome link recorded':'Selected; device outcome pending':d.status),'caption'));
     if(d.explanation)item.append(nativeText('p','Model statement: '+d.explanation,'caption'));
     if(d.error)item.append(nativeText('p',d.error,'caption'));
     const usage=d.calls||[],tokens=usage.map(c=>c.usage?.completion_tokens);
     item.append(nativeText('p',usage.length+' recorded inference '+(usage.length===1?'attempt':'attempts')+(tokens.length&&tokens.every(Number.isFinite)?' · '+tokens.reduce((a,b)=>a+b,0)+' output tokens':''),'caption'));card.decisionRows.append(item);
    }
    if(world.agent?.artifact){const link=nativeText('a','Original model responses and public inputs');link.href='/'+world.agent.artifact;link.target='_blank';link.rel='noopener';card.decisionRows.append(link);}
   }
   const inputs=decision?.images||[],signature=inputs.map(i=>i.image_sha256).join('|');card.visual.hidden=!inputs.length;
   if(card.visualGrid.dataset.signature!==signature){
    card.visualGrid.replaceChildren();card.visualGrid.dataset.signature=signature;
    for(const input of inputs){const figure=document.createElement('figure'),picture=document.createElement('img');
     picture.src='/'+input.path;picture.alt='Actual agent input: '+input.view+', world '+world.id+', observation '+input.revision;
     figure.append(picture,nativeText('figcaption',input.view+' · revision '+input.revision+' · physics step '+input.step,'caption'));card.visualGrid.append(figure);}
   }
   let chipIndex=0;
   const milestones=[['Grasp',events.some(e=>e.outcome==='bilateral_grasp')],['Measurement deposit',events.some(e=>e.outcome==='verified_deposit'&&e.station==='measurement')],['Fresh reweigh',masses.some(e=>e.label==='fresh')]];
   if(run.room?.physical_route.includes('compression'))milestones.push(['Compression deposit',events.some(e=>e.outcome==='verified_deposit'&&e.station==='compression')]);
   milestones.push(['Assay',events.some(e=>e.outcome==='assay')],['Archive',events.some(e=>e.outcome==='verified_deposit'&&e.station==='archive')]);
   for(const [label,done] of milestones){
    const chip=card.chips[chipIndex++];chip.textContent=(done?'✓ ':run.finalized?'— ':'○ ')+label+(!done&&run.finalized?' (not performed)':'');chip.className='milestone'+(done?' done':'');
   }
   card.chips.forEach((chip,i)=>chip.hidden=i>=milestones.length);
   drawNativeRange(card,world.range_scan,events);
   const ledgerEvents=events.filter(e=>['mass','assay','support_observation','measurement_quality_failed','loading_recovery_started','loading_recovery_completed','assay_loading_refused','spatial_loading_refused','spatial_loading_observation','compression_guard_closed','assay_submitted','spatial_process_started','spatial_mesh_applied','compression_guard_opened','range_occupancy_updated','range_replanned','range_navigation_stopped'].includes(e.outcome)||['weigh','withdraw','accept','inspect'].includes(e.action)||e.outcome==='operation_finished');
   const ledgerSignature=JSON.stringify(ledgerEvents);card.ledger.hidden=!ledgerEvents.length;
   if(card.ledgerRows.dataset.signature!==ledgerSignature){card.ledgerRows.dataset.signature=ledgerSignature;card.ledgerRows.replaceChildren();
    for(const event of ledgerEvents){
     let label=(event.outcome||event.action).replaceAll('_',' ');
     if(event.outcome==='mass')label='Mass acquired: '+(event.mass_kg*1000).toFixed(3)+' g';
     else if(event.outcome==='support_observation')label='Separate support sensor: '+(Number.isFinite(event.external_support_force_N)?event.external_support_force_N.toFixed(5)+' N':'not recorded');
     else if(event.outcome==='assay')label='Assay acquired · '+(event.result?.provider==='newton_spatial_neo_hookean_v1'?'3D elastic compression':event.result?.provider||'provider not recorded')+(Number.isFinite(event.result?.hold_reaction_N)?' · '+event.result.hold_reaction_N.toFixed(2)+' N holding reaction':'')+(Number.isFinite(event.result?.elastic_strain_energy_J)?' · '+event.result.elastic_strain_energy_J.toExponential(4)+' J elastic energy':'');
     else if(event.outcome==='spatial_loading_refused')label='Compression refused · qualified port loading and robot clearance required';
     else if(event.outcome==='spatial_loading_observation')label='Compression loading verified · '+event.pad_contact_N.toFixed(5)+' N support · gripper released · robot clear';
     else if(event.outcome==='compression_guard_closed')label='Compression guard reached its closed position';
     else if(event.outcome==='assay_submitted')label='Instrument job submitted · '+event.job_id;
     else if(event.outcome==='spatial_process_started')label='Online GPU deformation solved · applying actual mesh in the instrument';
     else if(event.outcome==='spatial_mesh_applied')label='Solved specimen applied in instrument · '+event.provider_time_s.toFixed(3)+' s of compression cycle';
     else if(event.outcome==='compression_guard_opened')label='Compression guard reopened before releasing the result';
     else if(event.outcome==='loading_recovery_started')label='Physical regrasp started · earlier mass and assay invalidated';
     else if(event.action==='withdraw')label='Support withdrawal started · earlier mass and assay invalidated';
     else if(event.action==='weigh')label='New acquisition requested · previous current mass replaced';
     if(event.status)label+=' · '+event.status;
     if(event.reason)label+=' · '+event.reason.replaceAll('_',' ');
     const row=nativeText('li',label,'caption');row.append(nativeText('small',' · physics step '+event.step+(event.revision!==undefined?' · loading revision '+event.revision:'')));
     card.ledgerRows.append(row);
    }
    const artifact=history.find(e=>e.epoch===(world.epoch??0))?.artifact||run.id+'/live.json';
    const link=nativeText('a','Original episode event evidence');link.href='/'+artifact;link.target='_blank';link.rel='noopener';
    const row=document.createElement('li');row.append(link);card.ledgerRows.append(row);
   }
   card.trace.textContent=json({progress:p,controller_commands:run.requested_scientific_plans?.[world.id],model:world.agent,measurement_refusals:refusals,last_events:events.slice(-12),science:world.scientific_evaluation});
  }
  applyNativeFocus();
  $('nativeAudit').textContent=json({error:run.error,independent_audit:run.independent_audit,campaign_audit:run.campaign_audit,operations_completed:run.operations_completed,session:run.session_summary,scientific_plan:run.scientific_plan,proposal_origin:run.proposal_origin,contact_monitoring:run.contact_monitoring,reset_isolation:run.reset_isolation,environment_steps_per_second:run.environment_steps_per_second});
 }catch(e){$('nativeStatus').textContent=e.message;}finally{nativeBusy=false;}
}
$('nativeSelect').onchange=()=>{nativeSelectionFixed=true;const url=new URL(location.href);url.searchParams.set('view','nativeLabs');url.searchParams.set('native',$('nativeSelect').value);history.replaceState(null,'',url);pollNativeLabs();};
document.querySelector('[data-tab="nativeLabs"]').addEventListener('click',pollNativeLabs);
setInterval(pollNativeLabs,2000);
if(new URLSearchParams(location.search).get('view')==='nativeLabs'){tab('nativeLabs');pollNativeLabs();}
