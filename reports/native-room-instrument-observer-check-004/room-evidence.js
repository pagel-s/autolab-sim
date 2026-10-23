// Public recorded-event interpretation only. This does not score an experiment.
export function outcomeText(summary){
 const fields=['episodes','operational_success','scientific_valid','scientific_invalid','scientific_unscored'];
 if(!summary||fields.some(k=>!Number.isInteger(summary[k])||summary[k]<0)||summary.operational_success>summary.episodes||summary.scientific_valid+summary.scientific_invalid+summary.scientific_unscored!==summary.episodes)throw Error('Consistent recorded outcome counts required');
 return summary.episodes+' episodes · '+summary.operational_success+' operations completed · '+summary.scientific_valid+' scientifically valid · '+summary.scientific_invalid+' invalid · '+summary.scientific_unscored+' unscored';
}

export function massLineageAt(episodes,step,epoch){
 const episodeEvents=episodes.filter(e=>e.epoch===epoch).flatMap(e=>e.events);
 const calibration=episodeEvents.find(e=>e.outcome==='support_actuator_calibrated');
 const unknown=!!calibration&&calibration.contract!=='native-support-absolute-1';
 const events=episodeEvents.filter(e=>e.step<=step).sort((a,b)=>a.step-b.step);
 let mass=null,stale=false;
 for(const e of events){
  const withdrawal=calibration?e.outcome==='support_withdrawal_started':e.action==='withdraw';
  if(withdrawal||e.outcome==='loading_recovery_started')stale=mass!==null;
  if(e.outcome==='mass'){mass=e.mass_kg;stale=false;}
 }
 return {mass,stale,unknown,last:events.at(-1)};
}

// Interpret only the selected decision's released record. No evaluator, live
// pose, deposit support force or later measurement can fill a missing sensor.
export function decisionPublicEvidence(observation){
 if(!observation||!Array.isArray(observation.observations))throw Error('Released decision observations required');
 const latest=type=>{for(let i=observation.observations.length-1;i>=0;i--){const event=observation.observations[i];if(event?.type===type)return {event,index:i};}return {event:{},index:null};};
 const source=row=>({source_index:row.index,step:Number.isInteger(row.event.step)?row.event.step:null});
 const number=value=>Number.isFinite(value)?value:null,flag=value=>typeof value==='boolean'?value:null;
 const balance=latest('balance'),fixture=latest('external_support_sensor'),sample=latest('sample_location'),state=latest('instrument_state'),episode=latest('episode');
 const comparison=fixture.event.measured_load_comparison;
 return {world:observation.id,revision:observation.revision,epoch:episode.event.epoch??null,
  balance:{...source(balance),mass_kg:number(balance.event.mass_kg)},
  fixture:{...source(fixture),force_N:number(fixture.event.force_N),comparison:comparison?{
   balance_vertical_load_N:number(comparison.balance_vertical_load_N),external_vertical_load_N:number(comparison.external_vertical_load_N),
   fraction_of_observed_vertical_load_outside_balance:number(comparison.fraction_of_observed_vertical_load_outside_balance),basis:typeof comparison.basis==='string'?comparison.basis:null}:null},
  sample:{...source(sample),station:typeof sample.event.station==='string'?sample.event.station:null,custody:typeof sample.event.custody==='string'?sample.event.custody:null},
  freshness:{...source(state),mass_current:flag(state.event.mass_current),assay_current:flag(state.event.assay_current)}};
}
