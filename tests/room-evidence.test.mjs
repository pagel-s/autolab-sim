import test from 'node:test';
import assert from 'node:assert/strict';
import {massLineageAt} from '../viewer/room-evidence.js';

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
