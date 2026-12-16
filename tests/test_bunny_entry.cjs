const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const root=path.resolve(__dirname,'..');
function open(loaded,search=''){
  const nodes=new Map();
  const selector=(id)=>{
    if(!nodes.has(id))nodes.set(id,{
      textContent:'',innerHTML:'',dataset:{},handlers:{},
      querySelector:selector,querySelectorAll:()=>[],
      classList:{remove(){},add(){}},
      removeAttribute(){},setAttribute(){},focus(){},
      addEventListener(n,cb){this.handlers[n]=cb}
    });
    return nodes.get(id);
  };
  selector('#course-data').textContent=fs.readFileSync(path.join(root,'scripts/bunny_lessons.json'),'utf8');
  let stored=JSON.stringify(loaded);
  const ctx=vm.createContext({
    document:{querySelector:selector},window:{addEventListener(){}},
    URL,URLSearchParams,location:{search},
    localStorage:{getItem:()=>stored,setItem:(_key,v)=>{stored=v}}
  });
  vm.runInContext(fs.readFileSync(path.join(root,'web/bunny-classroom.js'),'utf8'),ctx);
  const choose=(id)=>{const s=selector('#lesson');s.value=id;s.handlers.change()};
  const action=(act)=>selector('#content').handlers.click({target:{closest:()=>({dataset:{act}})}});
  const option=(opt)=>selector('#content').handlers.click({target:{closest:()=>({dataset:{opt:String(opt)}})}});
  return {selector,choose,action,option,stored:()=>JSON.parse(stored)};
}
test('old shortcut, previous grade, and unfinished scene do not override the first lesson',()=>{
  const ui=open({active:'g5b-story',resume:{'g2a-morning':{tab:2,scene:3,q:2,won:true}},complete:{'g2a-room':true}},'?lesson=g2a-room');
  assert.equal(ui.selector('#lesson').value,'g2a-morning');
  assert.match(ui.selector('#content').innerHTML,/场景 1 \/ 4/);
  assert.match(ui.selector('#progress-text').textContent,/已完成 1 \/ 5/);
  ui.choose('g2a-room');
  assert.match(ui.selector('#content').innerHTML,/Where is my ball/);
  ui.action('next-scene');
  ui.choose('g2a-room');
  assert.match(ui.selector('#content').innerHTML,/场景 1 \/ 4/);
});
test('finishing the bunny lesson saves only completion and re-entry still starts at the beginning',()=>{
  const ui=open({});
  ui.choose('g2a-room');
  ui.action('start-quiz');
  for(const answer of [1,2,0]){ui.option(answer);ui.action('advance')}
  assert.deepEqual(ui.stored(),{complete:{'g2a-room':true}});
  const fresh=open(ui.stored());
  assert.equal(fresh.selector('#lesson').value,'g2a-morning');
  assert.match(fresh.selector('#content').innerHTML,/场景 1 \/ 4/);
  assert.match(fresh.selector('#progress-text').textContent,/已完成 1 \/ 5/);
});
