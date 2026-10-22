/* Human observer. Replay uses actual nodal arrays, without synthetic deformation. */
const el=id=>document.getElementById(id),run=new URLSearchParams(location.search).get('run')||'spatial-compression-qualification-002/baseline';
let data=null,index=0,playing=false,lastFrameTime=0,mesh=null,edges=null,upper=null;
el('play').disabled=true;el('frame').disabled=true;
const roomJob=run.match(/^((?:native-room-spatial-[a-z0-9-]+|native-room-plan-campaign-[a-z0-9-]+\/(?:development-rehearsal|final-execution)))\/session\/physical\/spatial-batches\/(batch-[0-9]{3})\/job-([0-9]+)$/);
const architectureJob=run.match(/^(architected-spatial-process-[0-9]{3})\/batch\/job-([0-9]+)$/);
if(!roomJob&&!architectureJob&&!/^spatial-compression-[a-z0-9-]+(?:\/(?:baseline|time-refined|stiffer|mesh-refined))?$/.test(run))throw new Error('Unsupported spatial run name');
el('runName').textContent=run;el('traceLink').href='/reports/'+run+'/spatial-trace.json';el('reportLink').href='/reports/'+run+'/qualification.json';
if(roomJob||architectureJob)el('reportLink').href='/reports/'+run.slice(0,run.lastIndexOf('/'))+'/batch.json';
const scene=new THREE.Scene();scene.background=new THREE.Color('#172b31');
const camera=new THREE.PerspectiveCamera(37,1,.001,5);let azimuth=.75,elevation=.35,distance=.17;const target=new THREE.Vector3(0,0,.025);
const renderer=new THREE.WebGLRenderer({antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,2));el('stage').append(renderer.domElement);
renderer.outputEncoding=THREE.sRGBEncoding;renderer.physicallyCorrectLights=true;
scene.add(new THREE.HemisphereLight(0xc8eaff,0x34423a,1.6));const light=new THREE.DirectionalLight(0xffffff,3);light.position.set(.1,-.1,.2);scene.add(light);
const ambient=new THREE.DirectionalLight(0x8bcabf,1.5);ambient.position.set(-.1,.05,.07);scene.add(ambient);
const floor=new THREE.Mesh(new THREE.PlaneGeometry(.3,.3),new THREE.MeshStandardMaterial({color:0x263c42,roughness:.85}));floor.position.z=-.0061;scene.add(floor);
const grid=new THREE.GridHelper(.20,20,0x5d7d7b,0x355254);grid.rotation.x=Math.PI/2;grid.position.z=-.006;scene.add(grid);
scene.add(new THREE.AxesHelper(.025));
function positionCamera(){camera.up.set(0,0,1);camera.position.set(target.x+distance*Math.cos(elevation)*Math.cos(azimuth),target.y-distance*Math.cos(elevation)*Math.sin(azimuth),target.z+distance*Math.sin(elevation));camera.lookAt(target);}
function resize(){const r=el('stage').getBoundingClientRect();renderer.setSize(r.width,r.height,false);camera.aspect=r.width/r.height;camera.updateProjectionMatrix();}
new ResizeObserver(resize).observe(el('stage'));positionCamera();
let drag=null;renderer.domElement.onpointerdown=e=>{drag=[e.clientX,e.clientY];renderer.domElement.setPointerCapture(e.pointerId);};
renderer.domElement.onpointermove=e=>{if(!drag)return;azimuth+=(e.clientX-drag[0])*.008;elevation=Math.max(-.1,Math.min(1.4,elevation+(e.clientY-drag[1])*.006));drag=[e.clientX,e.clientY];positionCamera();};
renderer.domElement.onpointerup=()=>drag=null;renderer.domElement.onpointercancel=()=>drag=null;
renderer.domElement.addEventListener('wheel',e=>{e.preventDefault();distance=Math.max(.07,Math.min(.5,distance*Math.exp(e.deltaY*.001)));positionCamera();},{passive:false});
el('reset').onclick=()=>{azimuth=.75;elevation=.35;distance=.17;positionCamera();};
el('wire').onchange=()=>{if(edges)edges.visible=el('wire').checked;};
el('play').onclick=()=>{playing=!playing;el('play').textContent=playing?'Pause recorded physics':'Play recorded physics';if(index===data?.frames.length-1)index=0;lastFrameTime=performance.now();};
el('frame').oninput=()=>{playing=false;el('play').textContent='Play recorded physics';index=+el('frame').value;show();};
function updateGeometry(geometry,points){const values=geometry.attributes.position.array;data.surface_triangles.forEach((face,i)=>face.forEach((vertex,j)=>{for(let k=0;k<3;k++)values[i*9+j*3+k]=points[vertex][k];}));geometry.attributes.position.needsUpdate=true;geometry.computeVertexNormals();geometry.computeBoundingSphere();}
function show(){if(!data)return;const f=data.frames[index];el('frame').value=index;el('time').textContent=f.time_s.toFixed(3)+' s';
 updateGeometry(mesh.geometry,f.positions_m);edges.geometry.dispose();edges.geometry=new THREE.WireframeGeometry(mesh.geometry);upper.position.fromArray(f.upper_platen_center_m);
 el('force').textContent=f.upper_reaction_N[2].toFixed(2)+' N';el('height').textContent=(1000*f.height_m).toFixed(2)+' mm';el('width').textContent=(1000*f.width_x_m).toFixed(2)+' × '+(1000*f.width_y_m).toFixed(2)+' mm';el('energy').textContent=f.energy_J.toExponential(3)+' J';el('volume').textContent=f.min_volume_ratio.toFixed(3);
 el('work').textContent=Number.isFinite(f.external_platen_work_J)?f.external_platen_work_J.toExponential(3)+' J':'Not acquired';
 el('frameStatus').textContent='Exact solver snapshot '+(index+1)+' / '+data.frames.length+(Number.isFinite(f.contact_count)?' · '+f.contact_count+' generated near-contact candidates (some may carry zero force)':' · actual free-node instrument process output');drawCurve();}
function drawCurve(){const c=el('curve'),ctx=c.getContext('2d'),w=c.width,h=c.height,p=55;ctx.clearRect(0,0,w,h);const fs=data.frames,maxF=Math.max(1,...fs.map(f=>Math.abs(f.upper_reaction_N[2]))),initial=fs[0].upper_platen_center_m[2],maxD=Math.max(.001,...fs.map(f=>initial-f.upper_platen_center_m[2]));
 const xy=f=>[p+(w-p-20)*(initial-f.upper_platen_center_m[2])/maxD,h-p-(h-p-20)*Math.abs(f.upper_reaction_N[2])/maxF];
 ctx.strokeStyle='#44635e';ctx.beginPath();ctx.moveTo(p,15);ctx.lineTo(p,h-p);ctx.lineTo(w-15,h-p);ctx.stroke();ctx.fillStyle='#a7c3bb';ctx.font='13px system-ui';ctx.fillText('UPPER PLATEN REACTION / N',p+15,22);ctx.fillText(maxF.toFixed(1),8,28);ctx.fillText((maxD*1000).toFixed(1)+' mm prescribed travel',w-220,h-15);ctx.fillText('0',p-15,h-p+18);
 ctx.strokeStyle='#efb66a';ctx.lineWidth=2.5;ctx.beginPath();fs.forEach((f,i)=>{const q=xy(f);i?ctx.lineTo(...q):ctx.moveTo(...q);});ctx.stroke();const q=xy(fs[index]);ctx.fillStyle='#c5fff0';ctx.beginPath();ctx.arc(...q,6,0,Math.PI*2);ctx.fill();}
async function readRoomJob(){
 const response=await fetch(el('reportLink').getAttribute('href'),{cache:'no-store'});if(!response.ok)throw new Error('Completed room process batch not available');
 const batch=await response.json(),jobIndex=Number(roomJob?roomJob[3]:architectureJob[2]),result=batch.results?.[jobIndex],input=batch.inputs?.[jobIndex];
 if(!result?.trace_sha256||!input||result.specimen_id!==input.specimen_id)throw new Error('Room process identity/result missing');
 const responseTrace=await fetch(el('traceLink').getAttribute('href'),{cache:'no-store'});if(!responseTrace.ok)throw new Error('Room process trace not available');
 const bytes=await responseTrace.arrayBuffer(),digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),b=>b.toString(16).padStart(2,'0')).join('');
 if(digest!==result.trace_sha256)throw new Error('Room solver trace does not match the actual job result');
 data=JSON.parse(new TextDecoder().decode(bytes));if(data.specimen_id!==input.specimen_id)throw new Error('Trace specimen identity differs from room job');
 el('checks').replaceChildren();el('qualification').textContent='Process batch: '+batch.status+' · room qualification not verified';
 el('mesh').textContent=data.rest_positions_m.length+' free spatial nodes · '+data.tetrahedra.length+' tetrahedra · '+data.surface_triangles.length+' surface triangles · specimen '+data.specimen_id;
 el('provenance').textContent='Actual computed job trace SHA256 verified in browser · Newton '+batch.runtime.newton+' · '+result.device+' · '+(input.mass_kg*1000).toFixed(3)+' g · '+input.young_pa.toLocaleString()+' Pa synthetic modulus';
 if(data.architecture)el('mesh').textContent+=' · '+data.architecture.geometry.type.replaceAll('_',' ').toUpperCase()+' · '+(100*data.architecture.relative_density).toFixed(2)+'% occupied material volume';
 document.querySelector('.limits p').textContent='Online-solved room instrument job. Robot handling uses a rigid proxy; Newton owns the separate 3D deformable/contact process with zero gravity. Synthetic elastic material; no calibrated polymer, plasticity, fracture or soft-body grasping. Process completion does not establish full-room workflow success.';
 el('reportLink').textContent='Original process batch, job parameters and source hashes ↗';
 if(architectureJob){
  document.querySelector('.limits p').textContent='Capped, voxel-resolved architecture with actual free tetrahedral nodes and platen contact. Synthetic elastic constituent; self-contact disabled. No empirical calibration, continuum mesh-convergence, crush, plasticity or fracture claim. This numerical fixture does not qualify robot delivery.';
  const qResponse=await fetch('/reports/'+architectureJob[1]+'/qualification.json',{cache:'no-store'});
  if(qResponse.ok){const q=await qResponse.json();if(q.results?.[jobIndex]?.trace_sha256===digest){
   el('qualification').textContent='Numerical fixture: '+q.status+' (trace bound) · room delivery assessed separately';
   for(const c of q.checks||[]){const li=document.createElement('li');li.dataset.pass=c.passed;li.textContent=(c.passed?'✓ ':'× ')+c.name.replaceAll('_',' ');el('checks').append(li);}
  }}
  for(let i=0;i<batch.results.length;i++){const a=document.createElement('a');a.href='/spatial.html?run='+encodeURIComponent(architectureJob[1]+'/batch/job-'+i);a.textContent=batch.results[i].specimen_id.replaceAll('_',' ').toUpperCase();if(i===jobIndex)a.setAttribute('aria-current','page');el('variants').append(a);}
  const suiteResponse=await fetch('/reports/architected-spatial-qualification-001/qualification.json',{cache:'no-store'});
  if(suiteResponse.ok){const suite=await suiteResponse.json();if(suite.input_sha256?.['reports/'+run+'/spatial-trace.json']===digest){
   const a=document.createElement('a');a.href='/reports/architected-spatial-qualification-001/qualification.json';a.textContent='Numerical matrix '+suite.status+' · '+suite.checks.filter(c=>c.passed).length+' / '+suite.checks.length+' checks';el('provenance').append(document.createElement('br'),a);
  }}
  return;
 }
 const roomLink=document.createElement('a');roomLink.href='/?view=nativeLabs&native='+encodeURIComponent('reports/'+roomJob[1]+'/session/physical');roomLink.textContent='Return to this room and its execution evidence';el('variants').append(roomLink);
 const rootResponse=await fetch('/reports/'+roomJob[1]+'/qualification.json',{cache:'no-store'});
 let roomAuditName='spatial-room-audit.json';
 if(rootResponse.ok){const root=await rootResponse.json();el('qualification').textContent='Process batch: '+batch.status+' · room execution: '+root.status+' · independent room audit not verified';if(['room_plan','room_worlds'].includes(root.profile))roomAuditName='room-plan-audit.json';}
 const auditResponse=await fetch('/reports/'+roomJob[1]+'/'+roomAuditName,{cache:'no-store'});
 if(auditResponse.ok){
  const audit=await auditResponse.json(),traceName='session/physical/spatial-batches/'+roomJob[2]+'/job-'+jobIndex+'/spatial-trace.json';
  if(audit.input_sha256?.[traceName]===digest){el('qualification').textContent='Process batch: '+batch.status+' · room audit: '+audit.status+' (trace bound)';
   const auditLink=document.createElement('a');auditLink.href='/reports/'+roomJob[1]+'/'+roomAuditName;auditLink.textContent='Independent room audit · '+audit.checks.filter(c=>c.passed).length+' / '+audit.checks.length+' checks';el('provenance').append(document.createElement('br'),auditLink);}
 }
}
async function load(){try{
 if(roomJob||architectureJob){await readRoomJob();}
 else{const response=await fetch(el('reportLink').getAttribute('href'),{cache:'no-store'});if(!response.ok)throw new Error('Run qualification not available');const q=await response.json();el('qualification').textContent='Qualification: '+q.status.replaceAll('_',' ');
 el('checks').replaceChildren();for(const c of q.checks||[]){const li=document.createElement('li');li.dataset.pass=c.passed;li.textContent=(c.passed?'✓ ':'× ')+c.name.replaceAll('_',' ');el('checks').append(li);}
 if(!q.trace_sha256){el('frameStatus').textContent='No completed trace yet. '+(q.error||'Current state: '+q.status);if(!['failed','passed'].includes(q.status))setTimeout(load,5000);return;}
 const responseTrace=await fetch(el('traceLink').getAttribute('href'),{cache:'no-store'});if(!responseTrace.ok)throw new Error('Recorded trace unavailable');const bytes=await responseTrace.arrayBuffer();const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),b=>b.toString(16).padStart(2,'0')).join('');if(digest!==q.trace_sha256)throw new Error('Trace does not match qualification hash');
 data=JSON.parse(new TextDecoder().decode(bytes));el('mesh').textContent=q.particle_count+' free spatial nodes · '+q.tetrahedron_count+' tetrahedra · '+q.surface_triangle_count+' surface triangles · '+q.material.young_pa.toLocaleString()+' Pa synthetic modulus';el('provenance').textContent='Trace SHA256 verified in browser · '+q.runtime.newton+' Newton · '+q.device+' · '+q.dt_s.toExponential(3)+' s integration step';
 if(run.includes('/')){
  const suiteRun=run.split('/')[0],suiteResponse=await fetch('/reports/'+suiteRun+'/qualification.json',{cache:'no-store'});
  if(suiteResponse.ok){const suite=await suiteResponse.json(),caseName=run.split('/')[1],caseEvidence=suite.cases?.find(c=>c.name===caseName);
   if(caseEvidence?.trace_sha256===digest){el('qualification').textContent='Numerical suite: '+suite.status+' · case: '+q.status;
    for(const row of suite.cases||[]){if(!['baseline','time-refined','stiffer','mesh-refined'].includes(row.name))continue;const a=document.createElement('a');a.href='/spatial.html?run='+encodeURIComponent(suiteRun+'/'+row.name);a.textContent={baseline:'Baseline','time-refined':'Halved time step',stiffer:'Double stiffness','mesh-refined':'Refined mesh'}[row.name];if(row.name===caseName)a.setAttribute('aria-current','page');el('variants').append(a);}
    const a=document.createElement('a');a.href='/reports/'+suiteRun+'/qualification.json';a.textContent=suite.checks.filter(c=>c.passed).length+' / '+suite.checks.length+' numerical checks · original evidence ↗';el('provenance').append(document.createElement('br'),a);
   }
  }
 }
 }
 const geometry=new THREE.BufferGeometry();geometry.setAttribute('position',new THREE.Float32BufferAttribute(new Float32Array(data.surface_triangles.length*9),3));mesh=new THREE.Mesh(geometry,new THREE.MeshStandardMaterial({color:0xe8a451,roughness:.5,metalness:.05,side:THREE.DoubleSide}));scene.add(mesh);
 edges=new THREE.LineSegments(new THREE.WireframeGeometry(geometry),new THREE.LineBasicMaterial({color:0x6a3d1a,transparent:true,opacity:.5}));scene.add(edges);
 const material=new THREE.MeshStandardMaterial({color:0x9fbdc2,roughness:.3,metalness:.75});const pg=new THREE.BoxGeometry(...data.platen_size_m);const lower=new THREE.Mesh(pg,material);lower.position.z=-data.platen_size_m[2]/2;upper=new THREE.Mesh(pg,material);scene.add(lower,upper);
 el('frame').max=data.frames.length-1;index=0;show();el('play').disabled=false;el('frame').disabled=false;
 }catch(e){el('qualification').textContent='Evidence could not be verified';el('error').textContent=e.message;}}
function animate(t){requestAnimationFrame(animate);if(playing&&data&&t-lastFrameTime>=1000/30){index=(index+1)%data.frames.length;lastFrameTime=t;show();}renderer.render(scene,camera);}requestAnimationFrame(animate);load();
