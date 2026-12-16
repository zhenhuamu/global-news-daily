const assert=require('node:assert/strict');
const {test}=require('node:test');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const root=path.resolve(__dirname,'..');
const script=fs.readFileSync(path.join(root,'web/english-sync.js'),'utf8');
const loc=path.join(root,'scripts/english_sync');
const units=fs.readdirSync(loc).filter(n=>n.endsWith('.json')).flatMap(n=>JSON.parse(fs.readFileSync(path.join(loc,n),'utf8')));
function ui(data){
 const nodes=new Map(), clicks={};
 function make(){return {items:[],attr:{},value:'',_text:'',get textContent(){return this._text},set textContent(x){this._text=x},
   append(...children){this.items.push(...children);if(!this.value&&children[0]?.value!==undefined)this.value=String(children[0].value)},
   replaceChildren(){this.items=[];this.value=''},
   setAttribute(k,v){this.attr[k]=v},
   querySelectorAll(){return this.items},classList:{add(){},remove(){}},focus(){}}}
 const get=k=>{if(!nodes.has(k))nodes.set(k,make());return nodes.get(k)};
 get('units').textContent=JSON.stringify(data);
 get('grade').value='2';get('term').value='a';
 const stored={};
 vm.runInNewContext(script,{document:{getElementById:get,createElement:make},window:{},localStorage:{getItem:k=>stored[k],setItem:(k,v)=>{stored[k]=v}}});
 return {get,stored};
}
test('every published point has independently functional school and extension practice',()=>{
 const {get,stored}=ui(units);
 for(const u of units){
  get('grade').value=String(u.grade);get('term').value=u.term;get('term').onchange();
  get('unit').value=String(u.unit);get('unit').onchange();
  u.points.forEach((p,i)=>{
   get('point').value=String(i);get('point').onchange();
   for(const route of ['school','extra']){
    get(route).onclick();
    assert.equal(get(route).attr['aria-pressed'],'true');
    const body=get('lesson').items[0].items[1].items;
    const quiz=body[7], feedback=body[8], play=body[4];
    assert.equal(body[3].textContent,p[route][0]);
    let right=0;
    quiz.items.forEach(b=>{b.onclick();if(feedback.textContent.startsWith('答对了'))right++});
    assert.equal(right,1);
    play.onclick();assert.match(get('audio').textContent,/不支持朗读/);
   }
  });
 }
 assert.equal(Object.keys(JSON.parse(stored['gn-english-sync-v1'])).length,units.reduce((n,u)=>n+2*u.points.length,0));
});
test('a missing book does not silently substitute another edition',()=>{
 const {get}=ui(units.filter(x=>x.grade===2&&x.term==='a'));
 get('grade').value='3';get('term').value='b';get('term').onchange();
 assert.equal(get('unit').items.length,0);
 assert.match(get('lesson').items[0].textContent,/本册待校对/);
 assert.equal(get('school').disabled,true);
});
test('the end of a unit advances to the next module at its first school activity',()=>{
 const {get}=ui(units);
 get('unit').value='1';get('unit').onchange();
 get('point').value='3';get('point').onchange();
 get('extra').onclick();
 const body=get('lesson').items[0].items[1].items;
 const button=body.flatMap(e=>e.items).find(b=>b.textContent==='下一教学模块');
 assert.ok(button);
 button.onclick();
 assert.equal(get('unit').value,'2');
 assert.equal(get('point').value,'0');
 assert.equal(get('school').attr['aria-pressed'],'true');
});
