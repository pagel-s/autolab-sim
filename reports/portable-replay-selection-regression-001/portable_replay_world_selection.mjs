// Execute the actual exported selector, including DOM select's empty-on-unknown
// value semantics. This caught a real world0 -> world2 replay failure.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {join} from 'node:path';

const bundle=process.argv[2];
if(!bundle)throw Error('Exported bundle directory required');
const manifest=JSON.parse(readFileSync(join(bundle,'manifest.json'))),name=manifest.routes['/programs.js'],raw=readFileSync(join(bundle,name));
assert.equal(createHash('sha256').update(raw).digest('hex'),manifest.files[name].sha256);
const js=raw.toString(),optionsSource=js.match(/^function options\(.*$/m)?.[0],statement=js.match(/options\('job',.*?\);await loadHistory/)?.[0].replace(/await loadHistory$/,'');
assert.ok(optionsSource&&statement,'Actual exported DOM options and job-selection statement are required');
class FakeOption{constructor(text,value){this.textContent=text;this.value=value;}}
class Select{
 constructor(){this.options=[];this.selected='';}
 replaceChildren(...options){this.options=options;this.selected=options[0]?.value||'';}
 get value(){return this.selected;}
 set value(value){this.selected=this.options.some(option=>option.value===value)?value:'';}
}
const select=new Select(),el=id=>{assert.equal(id,'job');return select;};
const run=new Function('el','Option','view',optionsSource+';'+statement+';return el("job").value;');
let jobs=[{id:'world-0-epoch-0-job-1'}];
assert.equal(run(el,FakeOption,{jobs}),jobs[0].id);
jobs=[{id:'world-2-epoch-0-job-1'},{id:'world-2-epoch-0-job-2'}];
assert.equal(run(el,FakeOption,{jobs}),jobs[0].id,'Changing laboratory must select an existing job in the new laboratory');
select.value=jobs[1].id;
assert.equal(run(el,FakeOption,{jobs}),jobs[1].id,'Refreshing the same world must retain a valid manual job selection');
assert.equal(run(el,FakeOption,{jobs:[]}),'','A world without jobs has an empty selection');
console.log(JSON.stringify({status:'passed',actual_exported_javascript_sha256:manifest.files[name].sha256,checks:4,world_switch:'0 -> 2',manual_selection_preserved:true}));
