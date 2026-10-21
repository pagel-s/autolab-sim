/* Human operator controls; these APIs and evaluator data are not agent inputs. */
let operatorPending=false,operatorSignature='';
async function pollNativeOperator(){
 if($('nativeLabs').classList.contains('hidden')||operatorPending)return;
 try{
  const state=await request('/api/native/jobs');
  $('nativeOperatorControls').hidden=!state.enabled;
  $('nativeOperatorMode').textContent=state.enabled?'Local operator enabled · jobs survive observer restarts · GPU workers own their lease':'Read-only observer. Start serve_research.py with --operator to launch or stop native jobs.';
  const signature=JSON.stringify(state.jobs);
  if(signature===operatorSignature)return;operatorSignature=signature;
  $('nativeOperatorJobs').replaceChildren();
  for(const job of state.jobs.slice(-8).reverse()){
   const row=document.createElement('div');row.className='operator-job';
   const text=document.createElement('span');text.textContent=`${job.spec.kind} · ${job.spec.worlds} worlds · ${job.spec.provider} · ${job.status} · ${job.live_process_verified?'PID verified live':'no matching live coordinator'}`;
   const view=document.createElement('a');view.textContent='Inspect';view.href=job.viewer_url;
   row.append(text,view);
   if(job.live_process_verified){const stop=document.createElement('button');stop.textContent='Stop';stop.setAttribute('aria-label','Stop experiment '+job.id);stop.onclick=()=>operatorAction('/api/native/jobs/stop',{id:job.id});row.append(stop);}
   if(job.audit_status){const audit=document.createElement('span');audit.textContent='Independent audit: '+job.audit_status;row.append(audit);}
   if(job.error){const error=document.createElement('p');error.textContent=job.error;row.append(error);}
   $('nativeOperatorJobs').append(row);
  }
 }catch(error){$('nativeOperatorMode').textContent=error.message;}
}
async function operatorAction(path,body){
 if(operatorPending)return;operatorPending=true;$('nativeLaunch').disabled=true;
 try{const job=await request(path,body);$('nativeOperatorMessage').textContent='Job '+job.id+': '+job.status+'. Physics, audit and scientific outcomes are separate.';}
 catch(error){$('nativeOperatorMessage').textContent=error.message;}
 finally{operatorPending=false;$('nativeLaunch').disabled=false;operatorSignature='';pollNativeOperator();}
}
$('nativeLaunch').onclick=()=>operatorAction('/api/native/jobs/start',{kind:$('nativeJobKind').value,worlds:Number($('nativeJobWorlds').value),provider:$('nativeJobProvider').value});
setInterval(pollNativeOperator,2000);
document.querySelector('[data-tab="nativeLabs"]').addEventListener('click',pollNativeOperator);
pollNativeOperator();
