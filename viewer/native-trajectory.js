/* Recorded human evidence only. No inferred poses or reconstructed pixels. */
let nativeTraceData=null,nativeTraceRun='',nativeTraceLoading=false;
async function loadNativeTrace(){
 const run=$('nativeSelect').value;if(!run||nativeTraceLoading)return;
 nativeTraceLoading=true;$('nativeTraceStatus').textContent='Loading recorded position samples…';
 try{
  const data=await request('/api/native/trajectory?run='+encodeURIComponent(run));
  if($('nativeSelect').value!==run)return;
  nativeTraceData=data;nativeTraceRun=run;
  const ids=[...new Set(data.frames.flatMap(f=>f.worlds.map(w=>w.id)))],select=$('nativeTraceWorld'),prior=select.value;
  select.replaceChildren();for(const id of ids)option(select,'World '+id,String(id));
  if(ids.includes(Number(prior)))select.value=prior;
  $('nativeTraceStep').max=Math.max(0,data.frames.length-1);$('nativeTraceStep').value=data.frames.length-1;
  renderNativeTrace();
 }catch(error){nativeTraceData=null;$('nativeTraceCanvas').getContext('2d').clearRect(0,0,1000,420);$('nativeTraceStatus').textContent=error.message;$('nativeTraceEvidence').textContent='No trajectory is available. No motion is invented.';}
 finally{nativeTraceLoading=false;}
}
function renderNativeTrace(){
 const data=nativeTraceData,canvas=$('nativeTraceCanvas'),ctx=canvas.getContext('2d');
 ctx.clearRect(0,0,canvas.width,canvas.height);
 if(!data?.frames.length){$('nativeTraceStatus').textContent='No recorded position samples';return;}
 const index=Number($('nativeTraceStep').value),frame=data.frames[index],id=Number($('nativeTraceWorld').value),current=frame.worlds.find(w=>w.id===id);
 const history=data.frames.slice(0,index+1).map(f=>f.worlds.find(w=>w.id===id)).filter(Boolean);
 const points=data.frames.flatMap(f=>f.worlds.filter(w=>w.id===id).flatMap(w=>[w.base_m,w.sample_m,w.tcp_m])).concat(data.stations.map(s=>s.position_m));
 const low=[0,1].map(a=>Math.min(...points.map(p=>p[a]))-.5),high=[0,1].map(a=>Math.max(...points.map(p=>p[a]))+.5);
 const scale=Math.min((canvas.width-100)/(high[0]-low[0]),(canvas.height-80)/(high[1]-low[1]));
 const left=(canvas.width-(high[0]-low[0])*scale)/2;
 const xy=p=>[left+(p[0]-low[0])*scale,canvas.height-40-(p[1]-low[1])*scale];
 ctx.fillStyle='#f3f7f4';ctx.fillRect(0,0,canvas.width,canvas.height);ctx.font='15px system-ui';
 ctx.strokeStyle='#49685b';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(25,canvas.height-25);ctx.lineTo(25+scale,canvas.height-25);ctx.stroke();
 ctx.fillStyle='#284d40';ctx.fillText('1 m · local XY',25,canvas.height-35);
 for(const station of data.stations){const [x,y]=xy(station.position_m);ctx.fillStyle='#d5e2d8';ctx.fillRect(x-15,y-15,30,30);ctx.fillStyle='#284d40';ctx.fillText(station.id,x+20,y-9);}
 for(const [key,color] of [['base_m','#2875b9'],['sample_m','#d97824'],['tcp_m','#855cb9']]){
  ctx.strokeStyle=color;ctx.lineWidth=3;ctx.beginPath();
  history.forEach((w,i)=>{const [x,y]=xy(w[key]);if(i===0||w.reset_before_sample||w.epoch!==history[i-1].epoch)ctx.moveTo(x,y);else ctx.lineTo(x,y);});ctx.stroke();
  if(current){const [x,y]=xy(current[key]);ctx.fillStyle=color;ctx.beginPath();ctx.arc(x,y,key==='base_m'?9:6,0,2*Math.PI);ctx.fill();}
 }
 $('nativeTraceStatus').textContent=`World ${id}${Number.isInteger(current?.epoch)?' · episode '+current.epoch:''} · actual snapshot ${index+1}/${data.frames.length} · physics step ${frame.steps} · command ${current?.command.kind||'unavailable'}${current?.done?(current.operations_completed===true||current.epoch===undefined?' · operations completed':' · episode ended: '+(current.episode_status||'unscored')):''}`;
 $('nativeTraceEvidence').textContent=json({run:data.run,recorded_step:frame.steps,world:current,trajectory_sha256:data.trajectory_sha256,dropped_records:data.dropped_records,scope:data.scope});
}
$('nativeTraceStep').oninput=renderNativeTrace;$('nativeTraceWorld').onchange=renderNativeTrace;
$('nativeTraceRefresh').onclick=loadNativeTrace;
$('nativeTrajectoryPanel').ontoggle=()=>{if($('nativeTrajectoryPanel').open&&nativeTraceRun!==$('nativeSelect').value)loadNativeTrace();};
$('nativeSelect').addEventListener('change',()=>{if($('nativeTrajectoryPanel').open)loadNativeTrace();});
