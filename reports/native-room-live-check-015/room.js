/* Recorded human observer: native geometry and exact discrete evidence only. */
import {massLineageAt,decisionPublicEvidence} from '/room-evidence.js';
const el=id=>document.getElementById(id),bundle=new URLSearchParams(location.search).get('bundle')||'native-room-observer-003';
if(!/^[a-z0-9][a-z0-9-]{0,100}$/.test(bundle))throw Error('Unsupported observer bundle');
const base='/reports/'+bundle+'/',scene=new THREE.Scene();scene.background=new THREE.Color('#152c34');
const camera=new THREE.PerspectiveCamera(40,1,.002,100),renderer=new THREE.WebGLRenderer({antialias:true});
renderer.setPixelRatio(Math.min(devicePixelRatio,2));renderer.outputEncoding=THREE.sRGBEncoding;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=.8;
renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;el('stage').append(renderer.domElement);
scene.add(new THREE.HemisphereLight(0xc9f3f4,0x60797b,.65));
const key=new THREE.DirectionalLight(0xfff3dc,1.6);key.position.set(-1,-3,10);key.castShadow=true;key.shadow.mapSize.set(2048,2048);Object.assign(key.shadow.camera,{left:-10,right:10,top:10,bottom:-10,near:.2,far:30});key.shadow.bias=-.0005;scene.add(key);
const fill=new THREE.DirectionalLight(0x9bdefb,.5);fill.position.set(8,6,8);scene.add(fill);
let model=null,evidence=null,world=null,manifest=null,groups=new Map(),container=null,markers=null,pathGroup=null,specimen=null,robotRoot=null,request=0,playing=false,lastTime=0,imageRequest=0,imageUrl=null,liveBusy=false,livePaused=false,lastLivePose=null,lastLivePoseObserved=null,displayedEvidence=null,renderDirty=true;
let instrumentInspection=null,instrumentLoading=false,instrumentRequest=0,latestInstrumentJobs=[],latestLiveEpoch=null,pendingLiveFocus=null;
let target=new THREE.Vector3(3,4,.5),distance=15,azimuth=-2.1,elevation=.73;
function positionCamera(){camera.up.set(0,0,1);camera.position.set(target.x+distance*Math.cos(elevation)*Math.cos(azimuth),target.y+distance*Math.cos(elevation)*Math.sin(azimuth),target.z+distance*Math.sin(elevation));camera.lookAt(target);camera.updateMatrixWorld();renderDirty=true;}
function resize(){const r=el('stage').getBoundingClientRect();renderer.setSize(r.width,r.height,false);camera.aspect=r.width/r.height;camera.updateProjectionMatrix();renderDirty=true;}new ResizeObserver(resize).observe(el('stage'));positionCamera();
let drag=null;renderer.domElement.oncontextmenu=e=>e.preventDefault();renderer.domElement.onpointerdown=e=>{drag={x:e.clientX,y:e.clientY,pan:e.button===2||e.shiftKey};renderer.domElement.setPointerCapture(e.pointerId);};
renderer.domElement.onpointermove=e=>{if(!drag)return;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(drag.pan){const right=new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld,0),up=new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld,1);target.addScaledVector(right,-dx*distance*.0018);target.addScaledVector(up,dy*distance*.0018);}else{azimuth-=dx*.006;elevation=Math.max(-.05,Math.min(1.5,elevation+dy*.006));}drag.x=e.clientX;drag.y=e.clientY;positionCamera();};
renderer.domElement.onpointerup=()=>drag=null;renderer.domElement.onpointercancel=()=>drag=null;
renderer.domElement.addEventListener('wheel',e=>{e.preventDefault();distance=Math.max(.075,Math.min(40,distance*Math.exp(e.deltaY*.001)));positionCamera();},{passive:false});
async function verifiedBytes(url,expected){if(!url.startsWith('/reports/')||url.includes('..')||url.includes('\\'))throw Error('Evidence must remain in local reports');const response=await fetch(url,{cache:'no-store'});if(!response.ok)throw Error('Missing evidence: '+url);const raw=await response.arrayBuffer();const sha=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',raw)),v=>v.toString(16).padStart(2,'0')).join('');if(expected&&sha!==expected)throw Error('Evidence hash mismatch: '+url);return raw;}
async function hashed(url,expected){return JSON.parse(new TextDecoder().decode(await verifiedBytes(url,expected)));}
async function nativeImage(snapshot){const sequence=++imageRequest;el('nativeImage').hidden=true;el('nativeImage').removeAttribute('src');try{const raw=await verifiedBytes(snapshot.image,snapshot.image_sha256);if(sequence!==imageRequest)return;if(imageUrl)URL.revokeObjectURL(imageUrl);imageUrl=URL.createObjectURL(new Blob([raw],{type:'image/png'}));el('nativeImage').onload=()=>{if(sequence===imageRequest)el('nativeImage').hidden=false;};el('nativeImage').src=imageUrl;}catch(error){if(sequence===imageRequest)fail(error);}}
function geometry(g){let result;if(g.kind==='box')result=new THREE.BoxGeometry(g.size,g.size,g.size);else if(g.kind==='sphere')result=new THREE.SphereGeometry(g.radius,24,16);else if(g.kind==='cylinder'){result=new THREE.CylinderGeometry(g.radius,g.radius,g.height,32);if(g.axis==='Z')result.rotateX(Math.PI/2);else if(g.axis==='X')result.rotateZ(-Math.PI/2);}else if(g.kind==='mesh'){result=new THREE.BufferGeometry();result.setAttribute('position',new THREE.Float32BufferAttribute(g.points.flat(),3));result.setIndex(g.triangles.flat());result.computeVertexNormals();}else throw Error('Unsupported native primitive');return result;}
function dispose(root){if(!root)return;root.traverse(o=>{o.geometry?.dispose();if(Array.isArray(o.material))o.material.forEach(m=>m.dispose());else o.material?.dispose();});scene.remove(root);}
function createScene(data){dispose(container);container=new THREE.Group();scene.add(container);groups=new Map();for(const object of data.objects){let group=groups.get(object.group);if(!group){group=new THREE.Group();groups.set(object.group,group);container.add(group);}const m=object.material,material=new THREE.MeshStandardMaterial({color:new THREE.Color().fromArray(m.color),roughness:m.roughness,metalness:m.metallic,opacity:m.opacity,transparent:m.opacity<1,depthWrite:m.opacity>=.5,side:THREE.DoubleSide});const mesh=new THREE.Mesh(geometry(object.geometry),material);mesh.applyMatrix4(new THREE.Matrix4().fromArray(object.matrix));mesh.userData.nativePath=object.path;mesh.castShadow=m.opacity>=.5;mesh.receiveShadow=true;group.add(mesh);}applyWalls();}
function createRobot(data){dispose(robotRoot);robotRoot=null;if(!data)return;robotRoot=new THREE.Group();robotRoot.links=data.body_names.map(()=>{const group=new THREE.Group();robotRoot.add(group);return group;});for(const o of data.objects){const m=o.material,mesh=new THREE.Mesh(geometry(o.geometry),new THREE.MeshStandardMaterial({color:new THREE.Color().fromArray(m.color),roughness:m.roughness,metalness:m.metallic,side:THREE.DoubleSide}));mesh.applyMatrix4(new THREE.Matrix4().fromArray(o.matrix));mesh.castShadow=true;mesh.receiveShadow=true;robotRoot.links[o.body_index].add(mesh);}robotRoot.sample=new THREE.Mesh(new THREE.BoxGeometry(...data.sample_dimensions_m),new THREE.MeshStandardMaterial({color:0xffbd72,roughness:.4}));robotRoot.add(robotRoot.sample);scene.add(robotRoot);robotRoot.visible=false;renderDirty=true;}
function showRobot(pose){robotRoot.visible=true;robotRoot.links.forEach((link,i)=>{const p=pose.body_poses_m_xyzw[i];link.position.fromArray(p);link.quaternion.fromArray(p.slice(3));});robotRoot.sample.visible=!!pose.sample_pose_m_xyzw;if(pose.sample_pose_m_xyzw){robotRoot.sample.position.fromArray(pose.sample_pose_m_xyzw);robotRoot.sample.quaternion.fromArray(pose.sample_pose_m_xyzw.slice(3));}renderDirty=true;}
function applyWalls(){groups.get('/World/RoomShell')?.traverse(o=>{if(/^\/World\/RoomShell\/(BackWall|LeftWall|Cabinet[0-9]+|WallCabinet[0-9]+|WallTrim[0-9]+)$/.test(o.userData.nativePath||''))o.visible=el('walls').checked;});renderDirty=true;}
function makeMarker(radius,color){return new THREE.Mesh(new THREE.SphereGeometry(radius,20,14),new THREE.MeshStandardMaterial({color,emissive:color,emissiveIntensity:.35,roughness:.4}));}
function makeTracking(){dispose(markers);markers=new THREE.Group();markers.base=makeMarker(.075,0x6caeff);markers.tcp=makeMarker(.035,0xce9aff);markers.sample=makeMarker(.03,0xffbd72);markers.add(markers.base,markers.tcp,markers.sample);scene.add(markers);dispose(pathGroup);pathGroup=new THREE.Group();scene.add(pathGroup);for(const [field,color] of [['base_m',0x6caeff],['sample_m',0xffbd72]]){const points=[];for(let i=1;i<evidence.frames.length;i++){const a=evidence.frames[i-1].world,b=evidence.frames[i].world;if(a.epoch!==b.epoch||evidence.frames[i].boundary?.kind==='episode_reset')continue;points.push(...a[field],...b[field]);}const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.Float32BufferAttribute(points,3));pathGroup.add(new THREE.LineSegments(geo,new THREE.LineBasicMaterial({color,transparent:true,opacity:.5})));}pathGroup.visible=el('path').checked;}
function currentJob(){return evidence?.jobs.find(j=>j.job_id===el('job').value);}
function focus(kind){if(!world)return;if(kind==='robot'){const p=manifest?.schema_version==='native-live-room-observer-1'?lastLivePose:evidence.robot_samples?.[+el('frame').value];if(!p)return;target.set(p.root_pose_m_xyzw[0],p.root_pose_m_xyzw[1],.7);distance=3.3;azimuth=-2.5;elevation=.45;}else if(kind==='room'){const stations=world.network.stations;target.set(stations.reduce((a,s)=>a+s.bench_center_m[0],0)/stations.length,stations.reduce((a,s)=>a+s.bench_center_m[1],0)/stations.length,.55);distance=14;azimuth=-2.15;elevation=.77;}else{const cfg=world.network.spatial_instrument,station=world.network.stations.find(s=>s.id===cfg.station);target.set(station.sample_position_m[0],station.sample_position_m[1],kind==='material'?cfg.lower_surface_z_m+.02:1.35);distance=kind==='material'?.19:2.5;azimuth=-2.5;elevation=kind==='material'?.35:.3;}positionCamera();}
function setMode(){playing=false;el('play').textContent='Play recorded snapshots';const process=el('mode').value==='instrument',robot=el('mode').value==='robot',job=currentJob();if(process&&!job)throw Error('No native instrument snapshots for this world');if(robot&&!evidence.robot_samples?.length)throw Error('No actual link poses for this world');el('frame').max=(process?job.snapshots.length:robot?evidence.robot_samples.length:evidence.frames.length)-1;el('frame').value=0;el('nativeCapture').hidden=!process;show();}
function massAt(step,epoch){return massLineageAt(evidence.episodes,step,epoch);}
function show(){if(!evidence)return;const index=+el('frame').value,process=el('mode').value==='instrument',robot=el('mode').value==='robot',pose=robot?evidence.robot_samples[index]:null,job=currentJob(),snapshot=process?job.snapshots[index]:null;
 const frame=process?(evidence.frames.filter(f=>f.steps<=snapshot.step&&f.world.epoch===job.epoch).at(-1)||evidence.frames[0]):robot?(pose.trajectory_index!==undefined?evidence.frames[pose.trajectory_index]:(evidence.frames.filter(f=>f.steps<=pose.step).at(-1)||evidence.frames[0])):evidence.frames[index],step=snapshot?.step??pose?.step??frame.steps;
 for(const [key,field] of [['base','base_m'],['tcp','tcp_m'],['sample','sample_m']])markers[key].position.fromArray(frame.world[field]);markers.sample.visible=!process&&!robot;markers.tcp.visible=!robot;
 if(robotRoot)robotRoot.visible=robot;if(robot){showRobot(pose);markers.base.position.fromArray(pose.root_pose_m_xyzw);}
 if(specimen){container.remove(specimen);specimen.geometry.dispose();specimen.material.dispose();specimen=null;}
 for(const name of ['CompressionCrosshead','CompressionGuard'])groups.get('/World/'+name)?.position.set(0,0,0);
 if(process){const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.Float32BufferAttribute(snapshot.points_m.flat(),3));geo.setIndex(job.triangles.flat());geo.computeVertexNormals();specimen=new THREE.Mesh(geo,new THREE.MeshStandardMaterial({color:0xf0a45a,roughness:.38,metalness:.25,side:THREE.DoubleSide}));container.add(specimen);const root=model.root_positions_m.CompressionCrosshead;groups.get('/World/CompressionCrosshead')?.position.fromArray(snapshot.crosshead_pose_m.map((v,i)=>v-root[i]));groups.get('/World/CompressionGuard')?.position.set(0,0,job.guard_closed_z_m-model.root_positions_m.CompressionGuard[2]);nativeImage(snapshot);el('trace').href=job.trace;}else{imageRequest++;}
 el('command').textContent=robot&&!pose.command?'Command not sampled with link pose':frame.world.command?.requested_action?.action||frame.world.command?.kind||'Not recorded';const m=massAt(step,frame.world.epoch);el('mass').textContent=m.mass===null?'Not acquired':(m.mass*1000).toFixed(3)+' g'+(m.unknown?' · freshness unavailable':m.stale?' · stale':'');el('force').textContent=process?snapshot.force_N.toFixed(3)+' N':'Not in instrument snapshot';el('height').textContent=process?(snapshot.height_m*1000).toFixed(2)+' mm':'—';el('energy').textContent=process?snapshot.energy_J.toExponential(3)+' J':'—';el('event').textContent=m.last?'Last recorded event: '+(m.last.outcome||m.last.action||'device operation')+' · step '+m.last.step:'';
 el('snapshot').textContent=process?'Actual native applied state '+(index+1)+' / '+job.snapshots.length+' · physics step '+step+' · solver '+snapshot.provider_time_s.toFixed(3)+' s · marker positions sampled at step '+frame.steps:robot?'Actual native articulation '+(index+1)+' / '+evidence.robot_samples.length+' · physics step '+step+(pose.trajectory_index!==undefined?' · trajectory record '+(pose.trajectory_index+1)+' · episode '+pose.epoch:' · range scan '+pose.scan_id)+' · discrete states, no interpolation':'Exact recorded position sample '+(index+1)+' / '+evidence.frames.length+' · physics step '+step+' · episode '+frame.world.epoch;
 el('viewLabel').textContent=process?'FROZEN NATIVE ROOM + ACTUAL APPLIED INSTRUMENT STATE':robot?'AUTHORED ROOM + ACTUAL RECORDED ROBOT LINK POSES':'FROZEN NATIVE ROOM + RECORDED POSITION MARKERS';el('trackingLegend').textContent=robot?'Robot and carried sample use actual recorded poses. Other room geometry remains authored.':'Markers are recorded positions; robot articulation is not reconstructed.';
 displayedEvidence={step,epoch:frame.world.epoch,kind:robot?'actual link poses':process?'instrument snapshot':'position markers'};updateDecisionClock();renderDirty=true;
}
function selectedDecision(){return evidence?.agent_decisions?.[+el('decision').value];}
function updateDecisionClock(){
 const row=selectedDecision();if(!row)return;
 const state=displayedEvidence;
 el('decisionClock').textContent='World '+row.world+' · episode '+row.epoch+' · native operation result at step '+row.operation_result.step+'. '+(state?'Displayed '+state.kind+': step '+state.step+', episode '+state.epoch+'. ':'No recorded state selected. ')+'Decision and pose clocks are separate.';
}

function setupDecisions(){
 const rows=evidence?.agent_decisions||[];el('decisionPanel').hidden=!rows.length;el('decision').replaceChildren();
 if(!rows.length)return;
 const agent=manifest.agent;el('agentIdentity').textContent=agent.model+' · '+agent.contexts+' separate episode contexts · recorded inference';
 rows.forEach((row,index)=>{const option=document.createElement('option');option.value=index;option.textContent='Episode '+row.epoch+' · decision '+(row.decision+1)+' · '+row.command.action;el('decision').append(option);});showDecision();
}
function showDecision(){
 const row=selectedDecision();if(!row)return;const result=row.operation_result;
 updateDecisionClock();
 const facts=decisionPublicEvidence(row.observation);el('decisionFacts').replaceChildren();
 function card(label,value,source,note=''){
  const item=document.createElement('div'),title=document.createElement('dt'),reading=document.createElement('dd'),origin=document.createElement('small');
  title.textContent=label;reading.textContent=value;origin.textContent=(source.source_index===null?'No such sensor/event was released':'Released event '+source.source_index+(source.step===null?'':' · step '+source.step))+(note?' · '+note:'');item.append(title,reading,origin);el('decisionFacts').append(item);
 }
 const freshness=value=>value===true?'current':value===false?'not current':'unknown';
 card('Balance',facts.balance.mass_kg===null?'Not released':(facts.balance.mass_kg*1000).toFixed(3)+' g',facts.balance);
 card('External fixture',facts.fixture.force_N===null?'Not released':facts.fixture.force_N.toFixed(5)+' N',facts.fixture);
 card('Sample',facts.sample.station===null?'Not released':facts.sample.station+(facts.sample.custody?' / '+facts.sample.custody:''),facts.sample);
 card('Reported freshness','Mass '+freshness(facts.freshness.mass_current)+' · assay '+freshness(facts.freshness.assay_current),facts.freshness);
 const outside=facts.fixture.comparison?.fraction_of_observed_vertical_load_outside_balance;
 if(outside!==null&&outside!==undefined)card('Recorded load outside balance',(outside*100).toFixed(1)+'%',facts.fixture,'Stored comparison; sensor timestamps differ');
 el('decisionExplanation').textContent=row.explanation||'No public explanation recorded.';
 el('decisionAction').textContent='Actual selected command: '+JSON.stringify(row.command);
 el('decisionResult').textContent='Native result: '+result.status+(result.reason?' · '+result.reason:'');
 el('decisionObservation').textContent=JSON.stringify(row.observation,null,2);
 el('decisionPose').disabled=!evidence.robot_samples?.some(p=>p.epoch===row.epoch&&p.step<=result.step);
}
el('decision').onchange=showDecision;
el('decisionPose').onclick=()=>{
 const row=selectedDecision();if(!row)return;const samples=evidence.robot_samples||[];
 let index=-1;samples.forEach((p,i)=>{if(p.epoch===row.epoch&&p.step<=row.operation_result.step)index=i;});
 if(index<0)return;el('mode').value='robot';setMode();el('frame').value=index;show();focus('robot');
};
function renderProcedure(state){
 const p=state.procedure;el('procedurePanel').hidden=!p;el('procedureCommands').replaceChildren();
 if(!p)return;
 if(p.schema_version!=='audited-room-procedure-1'||p.scientific_success_inferred!==false||p.new_inference_during_execution!==false||p.reference_motion!==true)throw Error('Unsupported procedure provenance');
 el('procedureIdentity').textContent=p.model+' · revision '+p.model_revision.slice(0,8);
 el('procedureScope').textContent='One shared procedure. '+p.inference_stage+'. '+p.provenance_checks+' current provenance checks; '+p.captured_provenance_checks+' at launch. Scientific evaluation is separate.';
 const execution=state.procedure_execution,rows=execution?.commands||[];
 if(execution&&(execution.world!==state.world||execution.epoch!==state.epoch))throw Error('Procedure client belongs to another world or episode');
 function label(c){if(c.action==='move_sample')return 'Transfer → '+c.destination;if(c.action==='spatial_compression')return 'Compress · '+Number((c.strain*100).toPrecision(8))+'% strain';return {weigh:'Weigh',inspect_support:'Inspect fixture support',withdraw_support:'Park fixture support',accept_result:'Accept measurements and archive'}[c.action]||JSON.stringify(c);}
 p.procedure.commands.forEach((command,index)=>{
  const row=rows[index],item=document.createElement('li'),title=document.createElement('strong'),status=document.createElement('span');
  title.textContent=label(command);item.dataset.state='not-requested';status.textContent='No client request recorded';
  if(row){
   if(row.index!==index||JSON.stringify(row.command)!==JSON.stringify(command)||row.scientific_validity_inferred!==false)throw Error('Procedure prefix differs from recorded model selection');
   item.dataset.state=row.status;
   if(row.status==='native_result_recorded'){
    const r=row.device_result;item.dataset.state=r.status;status.textContent='Device '+r.status+(r.reason?' · '+r.reason:'')+' · boundary '+row.after_revision;
   }else if(row.status==='request_recorded')status.textContent='Client request recorded · native result pending';
   else if(row.status==='client_error')status.textContent='Client error · '+(row.client_error||'see source journal');
   else throw Error('Unknown recorded client state');
  }
  item.append(title,status);el('procedureCommands').append(item);
 });
 const last=rows.filter(r=>r.after_revision!==null).at(-1);
 el('procedureClock').textContent=execution?'Own-world client journal · episode '+execution.epoch+(last?' · latest result boundary '+last.after_revision:' · no native result boundary yet')+'. Client, pose and camera clocks are separate.':'Client journal not yet available for this laboratory.';
 el('procedureRaw').textContent=JSON.stringify(p.procedure,null,2);el('procedureEvidence').href=base+manifest.procedure_evidence;
}
function clearInstrumentInspection(){
 instrumentInspection=null;instrumentRequest++;instrumentLoading=false;playing=false;imageRequest++;
 if(specimen){specimen.parent?.remove(specimen);specimen.geometry.dispose();specimen.material.dispose();specimen=null;}
 for(const name of ['CompressionCrosshead','CompressionGuard'])groups.get('/World/'+name)?.position.set(0,0,0);
 el('nativeImage').hidden=true;el('frame').disabled=true;el('trace').hidden=true;el('mode').value='robot';el('instrumentReadings').hidden=true;
 document.querySelector('#nativeCapture h3').textContent='Actual native camera · independent timestamp';el('nativeImage').alt='Latest actual native camera; camera timestamp is separate from robot pose';
 el('play').textContent=livePaused?'Resume live updates':'Pause live updates';renderDirty=true;
}
function resumeLive(kind='room'){
 clearInstrumentInspection();livePaused=false;el('mode').value='robot';el('play').textContent='Pause live updates';
 document.querySelector('#nativeCapture h3').textContent='Actual native camera · independent timestamp';
 el('nativeImage').alt='Latest actual native camera; camera timestamp is separate from robot pose';
 pendingLiveFocus=kind;refreshLive();
}
function syncInstrumentCatalog(data){
 latestInstrumentJobs=(data.instrument_catalog||[]).filter(j=>j.ready&&j.world===data.world&&j.epoch===data.epoch);
 const selected=el('job').value,names=latestInstrumentJobs.map(j=>j.job_id);
 if(JSON.stringify([...el('job').options].map(o=>o.value))!==JSON.stringify(names)){
  el('job').replaceChildren();for(const job of latestInstrumentJobs){const option=document.createElement('option');option.value=job.job_id;option.textContent=job.job_id+' · recorded · '+job.operation_status;el('job').append(option);}
  el('job').value=names.includes(selected)?selected:names.at(-1)||'';
 }
 el('job').disabled=!names.length;el('mode').disabled=false;
 el('mode').querySelector('[value=robot]').disabled=false;
 el('mode').querySelector('[value=instrument]').disabled=!names.length;
 el('mode').querySelector('[value=instrument]').textContent='Recorded compression readbacks';
 el('mode').querySelector('[value=route]').disabled=true;el('material').disabled=!names.length;
}
async function loadInstrumentInspection(kind='material'){
 if(!world)return;
 const job=el('job').value,id=world.world,sequence=request,token=++instrumentRequest;
 if(!latestInstrumentJobs.some(j=>j.job_id===job))return;
 instrumentLoading=true;el('error').textContent='Loading actual recorded instrument readbacks…';
 try{
  const response=await fetch('/api/room-instrument?bundle='+encodeURIComponent(bundle)+'&world='+id+'&job='+encodeURIComponent(job),{cache:'no-store'}),data=await response.json();
  if(!response.ok)throw Error(data.error||'Recorded instrument evidence unavailable');
  if(sequence!==request||token!==instrumentRequest||world.world!==id)return;
  if(data.schema_version!=='recorded-native-instrument-1'||data.world!==id||data.epoch!==latestLiveEpoch||data.job_id!==job||data.interpolation!==false||data.robot_poses_included!==false||data.scientific_success_inferred!==false||data.snapshots.length!==6)throw Error('Instrument response differs from selected world/job');
  instrumentInspection=data;playing=false;el('mode').value='instrument';el('frame').disabled=false;el('frame').max=data.snapshots.length-1;el('frame').value=0;
  el('play').textContent='Play recorded snapshots';el('play').disabled=false;el('nativeCapture').hidden=false;el('trace').hidden=false;el('trace').href=data.trace;
  document.querySelector('#nativeCapture h3').textContent='Recorded native instrument camera';el('nativeImage').alt='Original native camera at the selected applied mesh/actuator snapshot';
  el('error').textContent='';showInstrumentInspection();focus(kind);
 }catch(error){if(sequence===request&&token===instrumentRequest){el('error').textContent=error.message;el('mode').value=instrumentInspection?'instrument':'robot';if(instrumentInspection)el('job').value=instrumentInspection.job_id;}}
 finally{if(token===instrumentRequest)instrumentLoading=false;}
}
function showInstrumentInspection(){
 if(!instrumentInspection)return;
 const data=instrumentInspection,index=+el('frame').value,snapshot=data.snapshots[index];
 if(specimen){specimen.parent?.remove(specimen);specimen.geometry.dispose();specimen.material.dispose();}
 const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.Float32BufferAttribute(snapshot.points_m.flat(),3));geo.setIndex(data.triangles.flat());geo.computeVertexNormals();
 specimen=new THREE.Mesh(geo,new THREE.MeshStandardMaterial({color:0xf0a45a,roughness:.38,metalness:.25,side:THREE.DoubleSide}));container.add(specimen);
 if(robotRoot)robotRoot.visible=false;if(markers)markers.visible=false;
 const origin=model.root_positions_m.CompressionCrosshead;groups.get('/World/CompressionCrosshead')?.position.fromArray(snapshot.crosshead_pose_m.map((v,i)=>v-origin[i]));
 groups.get('/World/CompressionGuard')?.position.set(0,0,data.guard_closed_z_m-model.root_positions_m.CompressionGuard[2]);
 el('command').textContent='Recorded compression · '+data.job_id;el('mass').textContent='Not sampled in this instrument snapshot';
 el('force').textContent=snapshot.force_N.toFixed(4)+' N';el('height').textContent=(snapshot.height_m*1000).toFixed(3)+' mm';el('energy').textContent=snapshot.energy_J.toExponential(4)+' J';
 el('instrumentReadings').hidden=false;el('inspectionForce').textContent=el('force').textContent;el('inspectionHeight').textContent=el('height').textContent;el('inspectionEnergy').textContent=el('energy').textContent;
 el('event').textContent='Recorded acquisition: '+data.operation_status+(data.operation_reason?' · '+data.operation_reason:'')+'. Scientific validity is separate.';
 el('outcome').textContent=data.material_validity;
 el('snapshot').textContent='RECORDED instrument readback '+(index+1)+' / '+data.snapshots.length+' · world '+data.world+' · episode '+data.epoch+' · native step '+snapshot.step+' · solver '+snapshot.provider_time_s.toFixed(3)+' s · no interpolation';
 el('cameraStep').textContent='Original camera at the same captured native step '+snapshot.step+'. Current live robot poses are not displayed.';
 el('viewLabel').textContent='RECORDED NATIVE MESH + ACTUATOR READBACK';el('trackingLegend').textContent='Robot hidden. Other room geometry remains authored. Inspection does not pause physics.';
 nativeImage(snapshot);renderDirty=true;
}
function liveHeader(state){
 const owner=state.runtime.both_processes_verified;
 const age=livePaused&&lastLivePoseObserved?lastLivePoseObserved.age+(performance.now()-lastLivePoseObserved.wall)/1000:state.pose_age_s;el('audit').textContent=(owner?'Owner verified':'No verified live owner')+' · '+(instrumentInspection?'recorded instrument inspection':'displayed pose age '+age.toFixed(1)+' s')+' · '+manifest.num_worlds+' laboratories · '+(state.procedure?'model procedure / reference motion':'reference motion skills');
}
async function refreshLive(){
 if(liveBusy||!world||manifest?.schema_version!=='native-live-room-observer-1')return;
 liveBusy=true;const sequence=request,id=world.world;
 try{
  const response=await fetch('/api/room-live?bundle='+encodeURIComponent(bundle)+'&world='+id,{cache:'no-store'}),data=await response.json();
  if(!response.ok)throw Error(data.error||'Live evidence unavailable');
  if(data.schema_version!=='native-live-room-state-1'||data.world!==id||data.pose?.epoch!==data.epoch)throw Error('Live response does not match this laboratory and epoch');
  if(sequence!==request||id!==world.world)return;
  if(instrumentInspection&&instrumentInspection.epoch!==data.epoch)clearInstrumentInspection();
  latestLiveEpoch=data.epoch;syncInstrumentCatalog(data);liveHeader(data);renderProcedure(data);if(!instrumentLoading)el('error').textContent='';
  if(instrumentInspection)return;
  if(livePaused&&lastLivePose){el('snapshot').textContent='Updates paused at native step '+lastLivePose.step+'. The displayed pose is the last inspected record; '+(data.runtime.both_processes_verified?'owner still verified.':'no verified live owner.');return;}
  lastLivePose=data.pose;lastLivePoseObserved={age:data.pose_age_s,wall:performance.now()};showRobot(data.pose);markers.visible=true;markers.base.position.fromArray(data.base_m);markers.tcp.position.fromArray(data.tcp_m);markers.sample.visible=false;
  if(pendingLiveFocus){focus(pendingLiveFocus);pendingLiveFocus=null;}
  const command=data.pose.command;el('command').textContent=command.requested_action?.action||command.kind;
  const eventStep=Math.min(data.steps,data.event_evidence_step),m=massLineageAt([{epoch:data.epoch,events:data.events}],eventStep,data.epoch);
  el('mass').textContent=m.mass===null?'Not observed':(m.mass*1000).toFixed(3)+' g'+(m.unknown?' · freshness unavailable':m.stale?' · stale':'');
  el('force').textContent='See actual native camera';el('height').textContent='Not sampled in this channel';el('energy').textContent='Not sampled in this channel';
  el('event').textContent=m.last?'Event evidence through step '+eventStep+': '+(m.last.outcome||m.last.action)+' · event step '+m.last.step:'Event evidence through step '+eventStep;
  const terminal=data.terminal_evaluation;
  el('outcome').textContent=terminal?'Recorded terminal status: '+terminal.status+' · scientific validity: '+String(terminal.scientifically_valid)+'. Full workflow audit remains separate.':data.execution_status==='failed'?'Native execution stopped: '+(data.execution_error||'reported failure')+'. Displayed poses are the last recorded state; no workflow success inferred.':'Episode '+data.epoch+' · '+data.episode_status+'. Complete workflow qualification is pending.';
  el('snapshot').textContent='Actual last native poses · physics step '+data.steps+' · pose age '+data.pose_age_s.toFixed(1)+' s · event evidence step '+eventStep+' · no interpolation';
  el('viewLabel').textContent='AUTHORED ROOM + ACTUAL LAST NATIVE ROBOT/SAMPLE POSES';
  el('trackingLegend').textContent='Other room/instrument geometry remains authored. Pose, event and native camera timestamps are separate.';
  if(data.native_image){
   const camera=data.native_image,bytes=Uint8Array.from(atob(camera.png_base64),c=>c.charCodeAt(0));
   const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),v=>v.toString(16).padStart(2,'0')).join('');
   if(digest!==camera.sha256)throw Error('Native camera bytes changed in observation');
   if(sequence!==request||instrumentInspection||livePaused)return;
   el('nativeCapture').hidden=false;el('nativeImage').hidden=false;el('nativeImage').src='data:image/png;base64,'+camera.png_base64;
   el('cameraStep').textContent='Actual camera step '+camera.step+' · image age '+camera.age_s.toFixed(1)+' s at read; separate from pose/event steps.';
  }else{el('nativeImage').hidden=true;el('cameraStep').textContent='A matching, stable camera/metadata pair is not yet available.';}
 }catch(error){if(sequence===request&&id===world?.world){el('procedurePanel').hidden=true;el('audit').textContent='Live evidence refresh unavailable · last displayed poses retained';el('error').textContent=error.message;}}
 finally{liveBusy=false;}
}
async function loadLiveWorld(){
 clearInstrumentInspection();latestInstrumentJobs=[];latestLiveEpoch=null;pendingLiveFocus=null;
 const sequence=++request;playing=false;evidence=null;el('decisionPanel').hidden=true;el('procedurePanel').hidden=true;lastLivePose=null;lastLivePoseObserved=null;el('play').disabled=true;el('frame').disabled=true;
 el('audit').textContent='Loading selected laboratory evidence…';el('snapshot').textContent='Waiting for selected laboratory; previous geometry is not current evidence.';for(const name of ['force','height','energy'])el(name).textContent='—';
 el('command').textContent='Waiting for this laboratory';el('mass').textContent='Not yet observed for this laboratory';el('outcome').textContent='Waiting for own-world evidence';el('nativeImage').hidden=true;el('cameraStep').textContent='Waiting for this laboratory camera';
 try{
  const selected=manifest.worlds.find(w=>w.world===+el('world').value);
  const [data,robotData]=await Promise.all([hashed(base+selected.scene,manifest.files_sha256[selected.scene]),hashed(base+selected.robot,manifest.files_sha256[selected.robot])]);
  if(sequence!==request)return;world=selected;model=data;createScene(data);createRobot(robotData);
  dispose(markers);markers=new THREE.Group();markers.base=makeMarker(.075,0x6caeff);markers.tcp=makeMarker(.035,0xce9aff);markers.add(markers.base,markers.tcp);markers.sample=makeMarker(.03,0xffbd72);scene.add(markers);
  dispose(pathGroup);pathGroup=null;el('path').disabled=true;el('mode').value='robot';for(const option of el('mode').options)option.disabled=true;
  el('mode').querySelector('[value=robot]').textContent='Actual native poses · live inspection';el('mode').disabled=true;el('job').disabled=true;
  el('robot').disabled=false;el('material').disabled=true;el('nativeCapture').hidden=false;el('trace').hidden=true;
  document.querySelector('#nativeCapture h3').textContent='Actual native camera · independent timestamp';el('nativeImage').alt='Latest actual native camera; camera timestamp is separate from robot pose';
  el('layout').textContent=world.network.room.layout_configuration?.id||world.network.id;el('stations').textContent=world.network.room.size_m.join(' × ')+' m · '+world.network.room.physical_route.length+' functional ports / '+world.network.room.workstations.length+' present stations';
  el('provenance').textContent='Frozen USD/native configuration and mesh digests are verified. Actual root/link/sample poses are read from the owning native worker records. A live process or preview does not establish workflow success.';
  el('console').href='/?view=nativeLabs&native='+encodeURIComponent(manifest.physical_run);el('play').disabled=false;el('play').textContent=livePaused?'Resume live updates':'Pause live updates';
  await refreshLive();focus('room');
 }catch(error){fail(error);}
}
async function loadWorld(){if(manifest?.schema_version==='native-live-room-observer-1')return loadLiveWorld();const sequence=++request;playing=false;displayedEvidence=null;el('decisionPanel').hidden=true;el('command').textContent='Loading own-world evidence';el('mass').textContent='Not loaded for this laboratory';el('outcome').textContent='Loading own-world outcomes';el('play').disabled=true;el('frame').disabled=true;try{const selected=manifest.worlds.find(w=>w.world===+el('world').value);const [data,ev,robotData]=await Promise.all([hashed(base+selected.scene,manifest.files_sha256[selected.scene]),hashed(base+selected.evidence,manifest.files_sha256[selected.evidence]),selected.robot?hashed(base+selected.robot,manifest.files_sha256[selected.robot]):null]);if(sequence!==request)return;world=selected;model=data;evidence=ev;setupDecisions();el('job').replaceChildren();for(const job of ev.jobs){const option=document.createElement('option');option.value=job.job_id;option.textContent=job.job_id+' · '+job.specimen_id;el('job').append(option);}createScene(data);createRobot(robotData);makeTracking();el('robot').disabled=!ev.robot_samples?.length;el('layout').textContent=world.network.room.layout_configuration?.id||world.network.id;el('stations').textContent=world.network.room.size_m.join(' × ')+' m · '+world.network.room.physical_route.length+' functional ports / '+world.network.room.workstations.length+' present stations';el('outcome').textContent=(manifest.evidence_kind==='unsuccessful_terminal_record'?'UNSUCCESSFUL WORKFLOW · original audit failed. ':manifest.evidence_kind==='audited_incomplete_workflow_record'?'INCOMPLETE / UNSCORED EPISODES · execution integrity audited. ':'')+(world.outcome_summary?'Recorded outcomes: '+world.outcome_summary.operational_success+' completed · '+world.outcome_summary.scientific_valid+' scientifically valid · '+world.outcome_summary.scientific_invalid+' invalid · '+world.outcome_summary.scientific_unscored+' unscored. ':'Recorded final outcomes: '+world.scientific_valid_episodes+' scientifically valid / '+evidence.episodes.length+' closed episodes. ')+'These are terminal outcomes, not scores for the selected snapshot.';el('provenance').textContent=data.objects.length+' USD-derived objects; scene and evidence SHA256 checked in this browser. Native audit artifact verified separately ('+manifest.room_audit.checks+' checks). '+(ev.robot_samples?.length?'Articulation mode applies actual discrete native link poses to their authored visual meshes; other modes retain their original samples.':'Original robot link poses were not recorded, so no articulated motion is invented.');el('console').href='/?view=nativeLabs&native='+encodeURIComponent(manifest.physical_run);el('mode').querySelector('[value=instrument]').disabled=!ev.jobs.length;el('mode').querySelector('[value=robot]').disabled=!ev.robot_samples?.length;el('mode').querySelector('[value=robot]').textContent=ev.robot_sample_source==='trajectory_progress'?'Native robot poses · all recorded phases':'Native robot poses · navigation samples';if(!ev.jobs.length&&el('mode').value==='instrument'||!ev.robot_samples?.length&&el('mode').value==='robot')el('mode').value='route';setMode();focus('room');el('play').disabled=false;el('frame').disabled=false;}catch(error){fail(error);}}
function fail(error){playing=false;el('decisionPanel').hidden=true;el('procedurePanel').hidden=true;el('error').textContent=error.message;el('play').disabled=true;el('frame').disabled=true;}
el('world').onchange=loadWorld;el('job').onchange=()=>{if(manifest?.schema_version==='native-live-room-observer-1'){loadInstrumentInspection();return;}if(el('mode').value==='instrument')setMode();};el('mode').onchange=()=>{if(manifest?.schema_version==='native-live-room-observer-1'){if(el('mode').value==='instrument')loadInstrumentInspection();else resumeLive();return;}try{setMode();}catch(e){fail(e);}};el('frame').oninput=()=>{playing=false;el('play').textContent='Play recorded snapshots';if(instrumentInspection)showInstrumentInspection();else show();};
el('play').onclick=()=>{if(instrumentInspection){playing=!playing;el('play').textContent=playing?'Pause recorded snapshots':'Play recorded snapshots';if(+el('frame').value===+el('frame').max)el('frame').value=0;lastTime=performance.now();return;}if(manifest?.schema_version==='native-live-room-observer-1'){livePaused=!livePaused;el('play').textContent=livePaused?'Resume live updates':'Pause live updates';refreshLive();return;}playing=!playing;el('play').textContent=playing?'Pause recorded snapshots':'Play recorded snapshots';if(+el('frame').value===+el('frame').max)el('frame').value=0;lastTime=performance.now();};el('walls').onchange=()=>{applyWalls();};el('path').onchange=()=>{if(pathGroup)pathGroup.visible=el('path').checked;renderDirty=true;};el('overview').onclick=()=>{if(instrumentInspection)resumeLive('room');else focus('room');};el('robot').onclick=()=>{if(manifest?.schema_version==='native-live-room-observer-1'){if(instrumentInspection)resumeLive('robot');else focus('robot');return;}if(!evidence?.robot_samples?.length)return;if(el('mode').value!=='robot'){el('mode').value='robot';setMode();}focus('robot');};el('instrument').onclick=()=>{if(currentJob()&&el('mode').value!=='instrument'){el('mode').value='instrument';setMode();}focus('instrument');};el('material').onclick=()=>{if(manifest?.schema_version==='native-live-room-observer-1'){loadInstrumentInspection();return;}if(!currentJob())return;el('mode').value='instrument';setMode();focus('material');};
function animate(now){requestAnimationFrame(animate);if(playing&&(evidence||instrumentInspection)&&now-lastTime>(el('mode').value==='instrument'?800:90)){const next=+el('frame').value+1;if(next>+el('frame').max){playing=false;el('play').textContent='Play recorded snapshots';}else{el('frame').value=next;if(instrumentInspection)showInstrumentInspection();else show();}lastTime=now;}if(renderDirty){renderer.render(scene,camera);renderDirty=false;}}requestAnimationFrame(animate);
renderer.domElement.addEventListener('webglcontextrestored',()=>{renderDirty=true;});
(async()=>{try{manifest=await hashed(base+'manifest.json');if(!['native-room-observer-1','native-live-room-observer-1'].includes(manifest.schema_version))throw Error('Unsupported native room export');if(manifest.schema_version==='native-room-observer-1')await hashed(manifest.room_audit.path,manifest.room_audit.sha256);for(const w of manifest.worlds){const option=document.createElement('option');option.value=w.world;option.textContent='World '+w.world+' · '+(w.network.room.layout_configuration?.id||w.network.id);el('world').append(option);}el('audit').textContent=manifest.schema_version==='native-live-room-observer-1'?'Checking native process and pose evidence…':(manifest.outcome_summary?'Recorded · '+manifest.num_worlds+' laboratories · '+manifest.outcome_summary.operational_success+' completed · '+manifest.outcome_summary.scientific_valid+' valid · '+manifest.outcome_summary.scientific_unscored+' unscored':'Recorded run · original workflow audit '+(manifest.room_audit.status||'passed')+' · '+manifest.num_worlds+' laboratories');el('manifest').href=base+'manifest.json';for(const limit of manifest.limits){const item=document.createElement('li');item.textContent=limit;el('limits').append(item);}await loadWorld();if(manifest.schema_version==='native-live-room-observer-1')setInterval(refreshLive,1500);}catch(error){fail(error);}})();
