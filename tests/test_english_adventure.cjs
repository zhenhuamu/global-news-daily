const assert=require('node:assert/strict');
const {test}=require('node:test');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const root=path.resolve(__dirname,'..');
const missions=require('../scripts/english_adventures.json');
const code=fs.readFileSync(path.join(root,'web/english-adventure.js'),'utf8');

function setup(){
 const db=new Map(), window={}, read=[];
 function make(tag,textContent='',className=''){
  const classes=new Set(className.split(/\s+/));
  return {tag,textContent,className,children:[],attrs:{},dataset:{},
   classList:{add:c=>classes.add(c),remove:c=>classes.delete(c)},
   focus(){}, append(...els){this.children.push(...els)}, replaceChildren(){this.children=[]},
   querySelector(tag){return this.children.find(x=>x.tag===tag)},
   querySelectorAll(tag){return this.children.filter(x=>x.tag===tag)},
   setAttribute(k,v){this.attrs[k]=v}, removeAttribute(k){delete this.attrs[k]}
  };
 }
 vm.runInNewContext(code,{window,localStorage:{getItem:k=>db.get(k),setItem:(k,v)=>db.set(k,v)}});
 const box=make('section');
 const all=(el=box)=>[el,...el.children.flatMap(x=>all(x))];
 const press=(s,scope=box)=>{const b=all(scope).find(x=>x.tag==='button'&&!x.disabled&&!x.hidden&&x.textContent===s);assert.ok(b,'active button: '+s);b.onclick()};
 const css=cls=>all().find(x=>x.className===cls);
 const load=(code='2a:2')=>window.mountEnglishAdventure(box,{grade:Number(code[0]),term:code[1],unit:Number(code.slice(3)),title:'教材单元',mission:missions[code]},line=>read.push(line),make);
 return {load,press,css,db,read};
}
test('66 textbook modules play two different props and read their own two clues',()=>{
 const {load,press,css,read}=setup();
 for(const [key,mission] of Object.entries(missions)){
  const [palette,first,second]=mission[8];
  load(key);
  assert.equal(css('scene').dataset.palette,palette);
  assert.equal(css('scene-prop').textContent,first);
  press('🔊 听这幕');
  press('下一幕');
  assert.equal(css('scene-prop').textContent,second);
  assert.equal(read.slice(-2).join(' '),mission[1]);
  press('开始闯关');
 }
 assert.equal(Object.keys(missions).length,66);
});
test('a wrong choice and a wrong word order cannot mark the unit complete',()=>{
 const {load,press,css,db}=setup();
 const mission=missions['2a:2'];
 load();press('下一幕');press('开始闯关');press(mission[5]);
 assert.match(css('feedback').textContent,/还差一点/);
 assert.equal(db.size,0);
 press(mission[4]);press('下一关：拼句');
 const words=mission[4].split(' ');
 for(const w of [...words].reverse())press(w,css('word-bank'));
 press('检查句子');
 assert.match(css('feedback').textContent,/再想一想/);
 assert.equal(db.size,0);
 press('撤回一个词');press('清空');
 for(const w of words)press(w,css('word-bank'));
 press('检查句子');
 assert.equal(db.get('gn-english-missions-v1:2a:2'),'done');
 assert.ok(css('badge-win'));
 assert.equal(db.has('gn-english-sync-v1'),false);
 press('再玩一次');assert.match(css('scene-prop').textContent,/🛏️/);
});
