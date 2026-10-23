// Human-only frozen final outcomes. This never writes to the device or agent API.
import {renderScientificConsequences} from '/scientific-consequences.js';

const container=document.getElementById('scientificConsequences'),cache=new Map();
let selection=0;
async function show({run,world}){
  const token=++selection;
  try{
    if(!cache.has(run))cache.set(run,fetch('/api/scientific-consequence?'+new URLSearchParams({run}),{cache:'no-store'}).then(async response=>{
      const payload=await response.json();
      if(!response.ok)throw Error(payload.error||'Recorded scientific explanation unavailable');
      if(payload.run!==run||payload.evaluator_only!==true||payload.never_agent_input!==true)throw Error('Scientific explanation boundary differs');
      return payload;
    }).catch(error=>{cache.delete(run);throw error;}));
    const payload=await cache.get(run);
    if(token===selection)renderScientificConsequences(container,payload,world);
  }catch(error){
    if(token!==selection)return;
    const paragraph=document.createElement('p');
    paragraph.textContent='Recorded final scientific explanation unavailable: '+error.message;
    container.replaceChildren(paragraph);
  }
}
globalThis.addEventListener('autolab-replay-selection',event=>show(event.detail));
const params=new URLSearchParams(location.search),world=Number(params.get('world')||0);
show({run:params.get('run')||'native-room-reference-program-002',world:Number.isInteger(world)&&world>=0&&world<4?world:0});
