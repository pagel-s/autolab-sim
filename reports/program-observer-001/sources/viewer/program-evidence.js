/* Human evidence projections. Missing, stale, operational and scientific states stay separate. */
export function evidenceUrl(path,sha){if(typeof path!=='string'||!path.startsWith('reports/')||path.split('/').includes('..'))throw Error('Owned evidence path required');return '/evidence?path='+encodeURIComponent(path)+(sha?'&sha256='+encodeURIComponent(sha):'');}
export function commandLabel(command){return({weigh:'Weigh specimen',inspect_support:'Read support force',withdraw_support:'Park external support',accept_result:'Accept and archive',move_sample:'Transfer → '+command.destination,spatial_compression:'Compress to '+(command.strain*100).toFixed(0)+'% strain'})[command.action]||command.action;}
export function nodeLabel(node){if(node.kind==='command')return commandLabel(node.command);if(node.kind==='stop')return 'End';const c=node.condition;return c.field.replace('instrument_state.','').replace('external_support_sensor.','')+' '+c.operator+(c.operator==='available'?'':' '+JSON.stringify(c.value)+' '+c.unit);}
export function publicReadings(observation){
 const rows=observation?.observations||[],latest=type=>rows.filter(r=>r.type===type).at(-1),state=latest('instrument_state'),mass=latest('balance'),support=latest('external_support_sensor'),assay=latest('assay');
 const numeric=x=>typeof x==='number'&&Number.isFinite(x),massCurrent=!!state&&state.mass_current===true&&mass?.revision===state.support_revision,assayCurrent=state?.assay_current===true;
 return {mass:mass&&numeric(mass.mass_kg)?{value:mass.mass_kg,unit:'kg',current:massCurrent}:null,support:support&&numeric(support.force_N)?{value:support.force_N,unit:'N',current:!!state&&support.revision===state.support_revision}:null,
  assay:assay&&numeric(assay.energy_J)?{value:assay.energy_J,unit:'J',current:assayCurrent}:null,
  measuredScore:massCurrent&&assayCurrent&&numeric(mass?.mass_kg)&&mass.mass_kg>0&&numeric(assay?.energy_J)?assay.energy_J/mass.mass_kg:null,
  revision:observation?.revision??null,scientificValidityInferred:false};
}
export function graphLayout(program){
 const depths=new Map([[program.entry,0]]),queue=[program.entry];
 for(let i=0;i<queue.length;i++){const id=queue[i],n=program.nodes[id],next=n.kind==='command'?[n.next]:n.kind==='branch'?[n.if_true,n.if_false]:[];for(const key of next)if(!depths.has(key)){depths.set(key,depths.get(id)+1);queue.push(key);}}
 const max=Math.max(...depths.values());for(const id of Object.keys(program.nodes))if(!depths.has(id))depths.set(id,max+1);
 const levels=new Map();for(const [id,level]of depths){if(!levels.has(level))levels.set(level,[]);levels.get(level).push(id);}
 const nodes=[],edges=[],width=680,height=(Math.max(...depths.values())+1)*98+35;
 for(const [level,ids]of levels)ids.forEach((id,i)=>nodes.push({id,node:program.nodes[id],x:(i+.5)*width/ids.length,y:level*98+35}));
 for(const {id,node}of nodes){if(node.kind==='command')edges.push({from:id,to:node.next,label:''});if(node.kind==='branch')edges.push({from:id,to:node.if_true,label:'true'},{from:id,to:node.if_false,label:'false'});}
 return {nodes,edges,width,height};
}
export function graphStates(journal,through=Infinity){
 const states=new Map();for(const row of journal?.nodes||[]){if(row.index>through)break;let status=row.status;
  if(row.kind==='command'&&status==='delivered'){const result=row.next_observation?.observations.filter(r=>r.type==='command_result').at(-1);status=result?.status==='refused'?'refused':result?.status==='completed'?'completed':'delivered';}
  states.set(row.node,{status,row});}return states;
}
export function outcome(terminal){if(!terminal)return {operation:'Not observed',science:'Unscored',tone:'neutral'};return {operation:terminal.operational_success===true?'Archived':'Incomplete',science:terminal.scientifically_valid===true?'Valid':terminal.scientifically_valid===false?'Invalid':'Unscored',tone:terminal.scientifically_valid===false?'bad':terminal.scientifically_valid===true?'good':'neutral'};}
export function sceneMode(view){return view.configured_scene_only?'Configured scene · no observed robot pose':view.native_runtime.verified?'Native state · latest sampled pose':'Recorded native state';}
export function latestPublicObservation(journal,through=Infinity){const nodes=(journal?.nodes||[]).filter(n=>n.index<=through);return nodes.at(-1)?.next_observation||nodes.at(-1)?.observation||journal?.initial_observation||null;}
