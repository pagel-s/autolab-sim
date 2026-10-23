// Actual viewer code: a slower old-world response must never replace new evidence.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';

const source=readFileSync(new URL('../viewer/native-manager.js',import.meta.url),'utf8'),requests=new Map(),renders=[],sceneCalls=[];
const elements=new Map(),element=id=>{if(!elements.has(id))elements.set(id,{value:'',hidden:false,replaceChildren(){},append(){},classList:{add(){},remove(){}}});return elements.get(id);};
class ProgramScene{constructor(){this.robot=null;}clearMaterial(){}setScene(value){sceneCalls.push(value.world);}setRobot(){throw Error('Missing native poses must not invent robot geometry');}focus(){}setWalls(){}}
const context=vm.createContext({ProgramScene,URLSearchParams,Map,Number,JSON,Math,Error,Promise,Option:class{},location:{search:''},
    document:{getElementById:element,hidden:true},history:{replaceState(){}},setInterval(){return 1;},clearInterval(){},
    fetch(url){return new Promise(resolve=>requests.set(url,resolve));},renders});
vm.runInContext(source.replace(/^import .*;\n/,''),context);
vm.runInContext('renderState=()=>renders.push({run,world,observedWorld:view.world});run="native-furnished-workflow-004";world=0;refresh(true);',context);
vm.runInContext('world=1;refresh(true);',context);
const tick=()=>new Promise(resolve=>setImmediate(resolve));
const response=(url,payload)=>{assert.ok(requests.has(url),url);requests.get(url)({ok:true,json:async()=>payload});};
response('/api/state?run=native-furnished-workflow-004&world=1',{world:1,pose_replay_available:false,geometry_scope:'configured'});await tick();
response('/api/scene?run=native-furnished-workflow-004&world=1',{world:1});await tick();
assert.equal(renders.length,1);assert.equal(renders[0].world,1);assert.equal(renders[0].observedWorld,1);
response('/api/state?run=native-furnished-workflow-004&world=0',{world:0,pose_replay_available:false});await tick();
assert.equal(renders.length,1,'Stale old-world response must not render');assert.deepEqual(sceneCalls,[1]);
const select=vm.runInContext('jobFor',context),jobs=[{id:'world-1-job-1'},{id:'world-1-job-2'}];
assert.equal(select(jobs,'world-0-job-1'),'world-1-job-2');assert.equal(select(jobs,'world-1-job-1'),'world-1-job-1');assert.equal(select([],''),'');
assert.equal([...requests.keys()].some(key=>key.includes('/api/robot')||key.includes('/api/trajectory')),false,'A live event stream without poses must not request or fabricate robot motion');
console.log(JSON.stringify({status:'passed',checks:9,stale_world_response_rejected:true,no_inferred_poses:true}));
