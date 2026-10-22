// Public recorded-event interpretation only. This does not score an experiment.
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
