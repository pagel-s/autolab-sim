// Execute the exported bootstrap against asynchronous case/world switches.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {join} from 'node:path';
import vm from 'node:vm';

const bundle=process.argv[2];
if(!bundle)throw Error('Exported bundle directory required');
const manifest=JSON.parse(readFileSync(join(bundle,'manifest.json')));
const blob=manifest.routes['/portable-scientific-consequences.js'];
const raw=readFileSync(join(bundle,blob));
assert.equal(createHash('sha256').update(raw).digest('hex'),manifest.files[blob].sha256);
const requests=[],renders=[],listeners=new Map(),replies=new Map();
const container={replaceChildren(...nodes){this.children=nodes;}};
const context={URLSearchParams,Map,Number,Error,location:{search:'?run=reference&world=0'},
  document:{getElementById(id){assert.equal(id,'scientificConsequences');return container;},createElement(){return {}; }},
  renderScientificConsequences(target,payload,world){assert.equal(target,container);renders.push({run:payload.run,world});},
  addEventListener(type,callback){listeners.set(type,callback);},
  fetch(url){requests.push(url);return new Promise(resolve=>replies.set(url,resolve));}};
vm.runInNewContext(raw.toString().replace(/^import .*;\n/m,''),context);
const tick=()=>new Promise(resolve=>setImmediate(resolve));
const emit=(run,world)=>listeners.get('autolab-replay-selection')({detail:{run,world,phase:'execution'}});
const reply=(run,boundary=true)=>replies.get('/api/scientific-consequence?run='+run)({ok:true,json:async()=>({run,evaluator_only:boundary,never_agent_input:true})});
emit('model',2);
reply('model');await tick();
assert.deepEqual(renders,[{run:'model',world:2}]);
reply('reference');await tick();
assert.equal(renders.length,1,'Slower prior-run response must not overwrite the selected run');
emit('model',3);await tick();
assert.deepEqual(renders.at(-1),{run:'model',world:3});
assert.equal(requests.filter(url=>url.endsWith('run=model')).length,1,'Same-run world changes reuse immutable recorded arithmetic');
emit('untrusted',0);reply('untrusted',false);await tick();
assert.equal(renders.length,2,'Agent-visible or unmarked payloads must never render as evaluator evidence');
assert.match(container.children[0].textContent,/boundary differs/);
console.log(JSON.stringify({status:'passed',checks:6,source_sha256:manifest.files[blob].sha256,late_response_rejected:true,per_world_selection_preserved:true}));
