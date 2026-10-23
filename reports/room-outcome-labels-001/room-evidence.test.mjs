import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {massLineageAt,decisionPublicEvidence,outcomeText} from '../viewer/room-evidence.js';

test('selected valid room is not called incomplete because a sibling is unscored',()=>{
 const room={episodes:2,operational_success:2,scientific_valid:2,scientific_invalid:0,scientific_unscored:0};
 const all={episodes:8,operational_success:7,scientific_valid:7,scientific_invalid:0,scientific_unscored:1};
 assert.equal(outcomeText(room),'2 episodes · 2 operations completed · 2 scientifically valid · 0 invalid · 0 unscored');
 assert.equal(outcomeText(all),'8 episodes · 7 operations completed · 7 scientifically valid · 0 invalid · 1 unscored');
 assert.equal(outcomeText(room).includes('INCOMPLETE'),false);
});

test('completed invalid conclusions remain distinct from unscored episodes',()=>{
 const text=outcomeText({episodes:4,operational_success:4,scientific_valid:2,scientific_invalid:2,scientific_unscored:0});
 assert.match(text,/4 operations completed/);assert.match(text,/2 invalid/);assert.match(text,/0 unscored/);
 assert.equal(text.includes('4 scientifically valid'),false);
});

test('inconsistent unknown or boolean outcome counts cannot become displayed success',()=>{
 const base={episodes:2,operational_success:2,scientific_valid:2,scientific_invalid:0,scientific_unscored:0};
 for(const change of [{episodes:1},{scientific_invalid:1},{operational_success:3},{scientific_valid:true},{scientific_unscored:null}])assert.throws(()=>outcomeText({...base,...change}),/Consistent recorded outcome/);
 assert.throws(()=>outcomeText(null),/Consistent recorded outcome/);
});

test('observed no-effect keeps fresh measured mass without correcting its value',()=>{
 const events=[{step:0,outcome:'support_actuator_calibrated',contract:'native-support-absolute-1'},
  {step:1,action:'withdraw'},{step:1,outcome:'support_withdrawal_started'},
  {step:800,outcome:'mass',mass_kg:.003},{step:900,action:'withdraw'},
  {step:900,outcome:'support_withdrawal_no_effect'}];
 const result=massLineageAt([{epoch:0,events}],900,0);
 assert.equal(result.mass,.003);assert.equal(result.stale,false);
 events.push({step:910,outcome:'loading_recovery_started'});
 assert.equal(massLineageAt([{epoch:0,events}],910,0).stale,true);
});

test('legacy withdrawal and new physical motion invalidate only their own epoch',()=>{
 const episodes=[{epoch:0,events:[{step:10,outcome:'mass',mass_kg:.008},{step:20,action:'withdraw'}]},
  {epoch:1,events:[{step:20,outcome:'support_actuator_calibrated',contract:'native-support-absolute-1'},
   {step:30,outcome:'mass',mass_kg:.007},{step:40,outcome:'support_withdrawal_started'}]}];
 assert.equal(massLineageAt(episodes,19,0).stale,false);
 assert.equal(massLineageAt(episodes,20,0).stale,true);
 assert.equal(massLineageAt(episodes,30,1).mass,.007);
 assert.equal(massLineageAt(episodes,40,1).stale,true);
 assert.equal(massLineageAt(episodes,30,2).mass,null);
});

test('an unknown actuator contract cannot imply known freshness',()=>{
 const r=massLineageAt([{epoch:0,events:[{step:0,outcome:'support_actuator_calibrated',contract:'future'},
  {step:1,outcome:'mass',mass_kg:.008}]}],1,0);
 assert.equal(r.unknown,true);assert.equal(r.mass,.008);
});

test('actual decision keeps absent fixture force unknown despite a deposit support force',()=>{
 const record=JSON.parse(readFileSync(new URL('../reports/native-room-model-episodes-001/agent-world-0-epoch-0.json',import.meta.url),'utf8'));
 const observation=record.decisions[2].observation,original=JSON.stringify(observation),facts=decisionPublicEvidence(observation);
 assert.equal(facts.balance.mass_kg,.0032257994259047825);assert.equal(facts.balance.source_index,4);assert.equal(facts.balance.step,25352);
 assert.equal(facts.fixture.force_N,null);assert.equal(facts.fixture.source_index,null);
 assert.equal(facts.sample.station,'measurement');assert.equal(facts.freshness.mass_current,true);assert.equal(facts.freshness.assay_current,false);
 assert.equal(JSON.stringify(observation),original);assert.equal('scientifically_valid' in facts,false);
});

test('actual support comparison is retained separately from asynchronously sampled mass and force',()=>{
 const record=JSON.parse(readFileSync(new URL('../reports/native-room-model-episodes-001/agent-world-3-epoch-0.json',import.meta.url),'utf8'));
 const facts=decisionPublicEvidence(record.decisions[11].observation);
 assert.equal(facts.world,3);assert.equal(facts.epoch,0);assert.equal(facts.balance.step,27360);assert.equal(facts.fixture.step,27632);
 assert.equal(facts.fixture.force_N,.05402505770325661);
 assert.equal(facts.fixture.comparison.external_vertical_load_N,.054023627191782);
 assert.equal(facts.fixture.comparison.fraction_of_observed_vertical_load_outside_balance,.6309683704819661);
 assert.notEqual(facts.fixture.force_N,facts.fixture.comparison.external_vertical_load_N);
});

test('a current flag cannot create a mass reading or a missing support sensor',()=>{
 const facts=decisionPublicEvidence({id:0,revision:1,observations:[{type:'instrument_state',mass_current:true,assay_current:false}]});
 assert.equal(facts.balance.mass_kg,null);assert.equal(facts.fixture.force_N,null);assert.equal(facts.freshness.mass_current,true);
});
