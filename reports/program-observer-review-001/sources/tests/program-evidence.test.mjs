import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {publicReadings,graphLayout,graphStates,outcome,sceneMode,evidenceUrl} from '../viewer/program-evidence.js';

test('a current state without readings creates no mass, support or score',()=>{
 const value=publicReadings({revision:1,observations:[{type:'instrument_state',mass_current:true,assay_current:true,support_revision:0}]});
 assert.equal(value.mass,null);assert.equal(value.support,null);assert.equal(value.measuredScore,null);assert.equal(value.scientificValidityInferred,false);
});
test('stale support revisions preserve measurements but cannot normalize energy',()=>{
 const observation={observations:[{type:'balance',mass_kg:.008,revision:0},{type:'assay',energy_J:.0008},{type:'external_support_sensor',force_N:.03,revision:0},{type:'instrument_state',mass_current:true,assay_current:true,support_revision:1}]};
 let value=publicReadings(observation);assert.equal(value.mass.value,.008);assert.equal(value.mass.current,false);assert.equal(value.support.current,false);assert.equal(value.measuredScore,null);
 observation.observations.at(-1).support_revision=0;value=publicReadings(observation);assert.equal(value.measuredScore,.1);assert.equal(value.scientificValidityInferred,false);
});
test('an actual current but biased reading is never promoted to scientific validity',()=>{
 const record=JSON.parse(readFileSync(new URL('../reports/native-room-probe-transfer-003/execution/session/client-world-0.json',import.meta.url)));
 const last=record.events.filter(e=>e.kind==='action').at(-1),value=publicReadings(last.next_observation);
 assert.equal(value.mass.current,true);assert.ok(value.support.value>.05);assert.ok(value.measuredScore>0);assert.equal(value.scientificValidityInferred,false);
 assert.deepEqual(outcome(last.terminal_evaluation),{operation:'Archived',science:'Invalid',tone:'bad'});
});
test('delivery can be refused, and journal scrubbing cannot borrow a future result',()=>{
 const journal={nodes:[{index:0,node:'a',kind:'command',status:'delivered',next_observation:{observations:[{type:'command_result',status:'refused'}]}},{index:1,node:'b',kind:'command',status:'delivered',next_observation:{observations:[{type:'command_result',status:'completed'}]}}]};
 const first=graphStates(journal,0);assert.equal(first.get('a').status,'refused');assert.equal(first.has('b'),false);assert.equal(graphStates(journal).get('b').status,'completed');
});
test('a cyclic program is finite in the graph and does not create executed nodes',()=>{
 const program={entry:'a',nodes:{a:{kind:'command',command:{action:'weigh'},next:'b'},b:{kind:'branch',condition:{field:'instrument_state.mass_current',operator:'eq',value:true,unit:'boolean'},if_true:'end',if_false:'a'},end:{kind:'stop'},unused:{kind:'stop'}}};
 const layout=graphLayout(program);assert.equal(layout.nodes.length,4);assert.equal(layout.edges.length,3);assert.ok(Number.isFinite(layout.height));assert.equal(graphStates(null).size,0);
});
test('an owned planning process and configured room are not live robot observations',()=>{
 assert.match(sceneMode({configured_scene_only:true,native_runtime:{verified:false},owner_verified:true}),/no observed robot pose/);
 assert.equal(outcome(null).science,'Unscored');assert.match(sceneMode({configured_scene_only:false,native_runtime:{verified:false}}),/Recorded/);
 assert.throws(()=>evidenceUrl('reports/../../secret'),/Owned evidence/);
});
