/* Native geometry and discrete readbacks. The observer never advances physics. */
const T=globalThis.THREE;
function geometry(g){
 if(g.kind==='box')return new T.BoxGeometry(g.size,g.size,g.size);
 if(g.kind==='sphere')return new T.SphereGeometry(g.radius,24,16);
 if(g.kind==='cylinder'){const a=new T.CylinderGeometry(g.radius,g.radius,g.height,32);if(g.axis==='Z')a.rotateX(Math.PI/2);else if(g.axis==='X')a.rotateZ(-Math.PI/2);return a;}
 if(g.kind==='mesh'){const a=new T.BufferGeometry();a.setAttribute('position',new T.Float32BufferAttribute(g.points.flat(),3));a.setIndex(g.triangles.flat());a.computeVertexNormals();return a;}
 throw Error('Unsupported native geometry');
}
function mesh(object){const m=object.material,a=new T.Mesh(geometry(object.geometry),new T.MeshStandardMaterial({color:new T.Color().fromArray(m.color),roughness:m.roughness,metalness:m.metallic,opacity:m.opacity??1,transparent:m.opacity<1,depthWrite:m.opacity>=.5,side:T.DoubleSide}));a.applyMatrix4(new T.Matrix4().fromArray(object.matrix));a.userData.nativePath=object.path;a.castShadow=m.opacity>=.5;a.receiveShadow=true;return a;}
function remove(group){if(!group)return;group.traverse(o=>{o.geometry?.dispose();if(Array.isArray(o.material))o.material.forEach(m=>m.dispose());else o.material?.dispose();});group.parent?.remove(group);}

export class ProgramScene{
 constructor(stage){
  this.stage=stage;this.scene=new T.Scene();this.scene.background=new T.Color('#dfe7df');
  this.camera=new T.PerspectiveCamera(43,1,.001,100);this.camera.up.set(0,0,1);
  this.renderer=new T.WebGLRenderer({antialias:true});this.renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));this.renderer.outputEncoding=T.sRGBEncoding;this.renderer.toneMapping=T.ACESFilmicToneMapping;this.renderer.toneMappingExposure=1.;
  this.renderer.shadowMap.enabled=true;this.renderer.shadowMap.type=T.PCFSoftShadowMap;stage.append(this.renderer.domElement);
  this.scene.add(new T.HemisphereLight(0xf1f7ef,0x7a8b83,.85));
  const key=new T.DirectionalLight(0xfff4df,1.4);key.position.set(-2,-3,13);key.castShadow=true;key.shadow.mapSize.set(2048,2048);Object.assign(key.shadow.camera,{left:-14,right:14,top:14,bottom:-14,near:.2,far:40});key.shadow.bias=-.0003;this.scene.add(key);
  const fill=new T.DirectionalLight(0xc8e8ee,.65);fill.position.set(10,9,10);this.scene.add(fill);
  this.target=new T.Vector3(5,4,.5);this.distance=17;this.azimuth=-2.15;this.elevation=.8;this.groups=new Map();this.labels=[];this.walls=false;
  this.resizeObserver=new ResizeObserver(()=>this.resize());this.resizeObserver.observe(stage);this.interactions();this.resize();this.positionCamera();
 }
 invalidate(){if(this.frame)return;this.frame=requestAnimationFrame(()=>{this.frame=null;this.renderer.render(this.scene,this.camera);for(const label of this.labels){const p=label.point.clone().project(this.camera);label.el.hidden=this.materialView||p.z>1||p.z< -1;label.el.style.left=((p.x+1)*50)+'%';label.el.style.top=((-p.y+1)*50)+'%';}});}
 resize(){const r=this.stage.getBoundingClientRect();if(!r.width||!r.height)return;this.renderer.setSize(r.width,r.height,false);this.camera.aspect=r.width/r.height;this.camera.updateProjectionMatrix();this.invalidate();}
 positionCamera(){this.camera.position.set(this.target.x+this.distance*Math.cos(this.elevation)*Math.cos(this.azimuth),this.target.y+this.distance*Math.cos(this.elevation)*Math.sin(this.azimuth),this.target.z+this.distance*Math.sin(this.elevation));this.camera.lookAt(this.target);this.camera.updateMatrixWorld();this.invalidate();}
 interactions(){
  const canvas=this.renderer.domElement;let drag=null;canvas.oncontextmenu=e=>e.preventDefault();
  canvas.onpointerdown=e=>{drag={x:e.clientX,y:e.clientY,pan:e.button===2||e.shiftKey};canvas.setPointerCapture(e.pointerId);};
  canvas.onpointermove=e=>{if(!drag)return;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(drag.pan){this.target.addScaledVector(new T.Vector3().setFromMatrixColumn(this.camera.matrixWorld,0),-dx*this.distance*.0018);this.target.addScaledVector(new T.Vector3().setFromMatrixColumn(this.camera.matrixWorld,1),dy*this.distance*.0018);}else{this.azimuth-=dx*.006;this.elevation=Math.max(.03,Math.min(1.5,this.elevation+dy*.006));}drag.x=e.clientX;drag.y=e.clientY;this.positionCamera();};
  canvas.onpointerup=canvas.onpointercancel=()=>drag=null;
  canvas.addEventListener('wheel',e=>{e.preventDefault();this.distance=Math.max(.075,Math.min(42,this.distance*Math.exp(e.deltaY*.001)));this.positionCamera();},{passive:false});
 }
 setScene(data){
  remove(this.room);remove(this.robot);remove(this.specimen);this.robot=null;this.specimen=null;this.data=data;this.materialView=false;
  for(const l of this.labels)l.el.remove();this.labels=[];this.groups=new Map();this.room=new T.Group();this.scene.add(this.room);
  for(const object of data.geometry.objects){let g=this.groups.get(object.group);if(!g){g=new T.Group();this.groups.set(object.group,g);this.room.add(g);}g.add(mesh(object));}
  for(const station of data.network.stations){const el=document.createElement('span');el.className='station-label';el.textContent=station.id;this.stage.append(el);this.labels.push({el,point:new T.Vector3(...station.bench_center_m).add(new T.Vector3(0,0,.75))});}
  this.setWalls(this.walls);this.focus('room');
 }
 setWalls(value){this.walls=value;this.groups.get('/World/RoomShell')?.traverse(o=>{if(/^\/World\/RoomShell\/(BackWall|LeftWall|WallTrim[0-9]+)$/.test(o.userData.nativePath||''))o.visible=value;});this.invalidate();}
 setRobot(data){remove(this.robot);this.robot=new T.Group();this.robot.links=data.body_names.map(()=>{const g=new T.Group();this.robot.add(g);return g;});for(const object of data.objects)this.robot.links[object.body_index].add(mesh(object));this.robot.sample=new T.Mesh(new T.BoxGeometry(...data.sample_dimensions_m),new T.MeshStandardMaterial({color:0xf5b675,roughness:.4}));this.robot.add(this.robot.sample);this.scene.add(this.robot);this.robot.visible=false;this.invalidate();}
 setPose(pose){this.clearMaterial();if(!this.robot)return;this.robot.visible=true;this.robot.links.forEach((link,i)=>{const p=pose.body_poses_m_xyzw[i];if(!p||p.length!==7)throw Error('Native robot pose does not match its body geometry');link.position.fromArray(p);link.quaternion.fromArray(p.slice(3));});this.robot.sample.visible=!!pose.sample_pose_m_xyzw;if(pose.sample_pose_m_xyzw){this.robot.sample.position.fromArray(pose.sample_pose_m_xyzw);this.robot.sample.quaternion.fromArray(pose.sample_pose_m_xyzw.slice(3));}this.invalidate();}
 clearMaterial(){remove(this.specimen);this.specimen=null;this.materialView=false;for(const name of ['CompressionCrosshead','CompressionGuard'])this.groups.get('/World/'+name)?.position.set(0,0,0);this.invalidate();}
 setMaterial(job,frame){
  remove(this.specimen);this.materialView=true;if(this.robot)this.robot.visible=false;
  const g=geometry({kind:'mesh',points:frame.points_m,triangles:job.triangles});this.specimen=new T.Mesh(g,new T.MeshStandardMaterial({color:0xe7a45c,roughness:.4,metalness:.2,side:T.DoubleSide}));this.scene.add(this.specimen);
  const roots=this.data.geometry.root_positions_m;this.groups.get('/World/CompressionCrosshead')?.position.fromArray(frame.crosshead_pose_m.map((v,i)=>v-roots.CompressionCrosshead[i]));this.groups.get('/World/CompressionGuard')?.position.set(0,0,job.guard_closed_z_m-roots.CompressionGuard[2]);this.invalidate();
 }
 focus(kind){if(!this.data)return;const cfg=this.data.network.spatial_instrument,station=this.data.network.stations.find(s=>s.id===cfg.station);if(kind==='room'){const size=this.data.network.room.size_m;this.target.set(size[0]*.47,size[1]*.47,.6);this.distance=17;this.azimuth=-2.15;this.elevation=.82;}else{this.target.set(station.sample_position_m[0],station.sample_position_m[1],kind==='material'?cfg.lower_surface_z_m+.02:1.15);this.distance=kind==='material'?.19:2.6;this.azimuth=-2.5;this.elevation=kind==='material'?.35:.35;}this.positionCamera();}
}
