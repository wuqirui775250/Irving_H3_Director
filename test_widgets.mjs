import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import path from 'node:path';
import {pathToFileURL} from 'node:url';

const root = path.resolve(process.argv[2]);
const source = fs.readFileSync(path.join(root, 'js/ng/h3s_node.js'), 'utf8');
const start = source.indexOf('const LATER =');
const end = source.indexOf('// A renamed Context');
const tail = source.slice(source.indexOf('function repairIrvingTail'), source.indexOf('function attach'));
const ctx = vm.createContext({console});
vm.runInContext(source.slice(start, end).replaceAll('export function', 'function') + tail, ctx);
const inserted = [['resume',true],['resume_delete_done',true],['control_strength',1],['control_start',0],['control_end',1],['models',''],['output','video'],['spectrum',false]];
function node() {
  return {widgets: [{name:'idea',value:'saved idea'}, {name:'prompt_override',value:'custom prompt'},
    ...inserted.map(([name,value])=>({name,value})), {name:'h3_director',value:'',serialize:false}]};
}
function get(n,k) {return n.widgets.find(w=>w.name===k).value;}
for (const trailingDOM of [false,true]) {
  for (const missing of [0,1,2,3,4,5,6,7,8]) {
    const n=node(); const names=new Set(inserted.slice(-missing || inserted.length).map(([k])=>k));
    const saved=n.widgets.filter(w=>w.name!=='h3_director'&&!names.has(w.name)).map(w=>w.value);
    if(trailingDOM) saved.push('');
    ctx.repairInsertedWidgets(n,saved);
    assert.equal(get(n,'prompt_override'),'custom prompt');
    for(const [key,value] of inserted) assert.equal(get(n,key),value,`${trailingDOM}/${missing}/${key}`);
  }
}
for (const values of [{output:'images',control_end:0.42},{output:false,control_end:0.42},{output:'images',control_end:''}]) {
  const n=node(); for(const [key,value] of Object.entries(values)) n.widgets.find(w=>w.name===key).value=value;
  ctx.repairIrvingTail(n);
  assert.equal(get(n,'output'),values.output==='images'?'images':'video');
  assert.equal(get(n,'control_end'),values.control_end===''?1:0.42);
  assert.equal(get(n,'prompt_override'),'custom prompt');
}
// Evaluate the actual generated onConfigure body, including the named branch.
const body=source.split('node.onConfigure = function (...args) {')[1].split('\n  };')[0];
const configure=new Function('node','args','configured','repairInsertedWidgets','repairLaterWidgets','repairIrvingTail','refresh','MIN_WIDTH',body);
const n=node(); n.properties={}; n.size=[1400,1000];
const named={shots:'[]',prompt_override:'keep me',resume:false,control_end:0.37,output:'images'};
configure(n,[{widgets_values:[],widgets_values_named:named}],null,ctx.repairInsertedWidgets,ctx.repairLaterWidgets,ctx.repairIrvingTail,()=>{},900);
assert.equal(get(n,'output'),'images'); assert.equal(get(n,'control_end'),0.37); assert.equal(get(n,'resume'),false);
// The original extension names already exist: every generated module must coexist.
const registered=new Set(['mmxd.ng.layout_growth','mmxd.ng.director_studio']);
globalThis.window={comfyAPI:{app:{app:{registerExtension(ext){assert(!registered.has(ext.name),`Duplicate extension: ${ext.name}`);registered.add(ext.name);}}},api:{api:{}}}};
globalThis.document={addEventListener(){}};
globalThis.fetch=async()=>({json:async()=>({})});
await import(pathToFileURL(path.join(root,'js/ng/h3s_node.js')));
assert(registered.has('irving.mmxd.ng.layout_growth'));
assert(registered.has('irving.mmxd.ng.director_studio'));
console.log('PASS: 18 legacy layouts, named restore, custom values, upstream coexistence');
