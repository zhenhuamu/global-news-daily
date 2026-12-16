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

test('five 2A lessons show exact short quotations with their printed page and hide them on other lessons',()=>{
  const ui=open({});
  const examples=[
    ['g2a-morning',8,'Brush your teeth.'],['g2a-room',14,'Where’s my ball?'],
    ['g2a-way',19,'I go to school by bus.'],['g2a-sport',27,'Let’s play football.'],
    ['g2a-sky',32,'The sun comes up.']
  ];
  for(const [id,page,en] of examples){
    ui.choose(id);
    const body=ui.selector('#textbook').innerHTML;
    assert.ok(body.includes('课本原文节选')&&body.includes('第 '+page+' 页'));
    assert.ok(body.includes(en));
    assert.ok(ui.selector('#content').innerHTML.includes('场景 1 / 4'));
  }
  ui.choose('g1b-picnic');
  assert.match(ui.selector('#textbook').innerHTML,/暂未加入可核对的课本原句/);
  assert.doesNotMatch(ui.selector('#textbook').innerHTML,/blockquote/);
});
test('phonics practises all five vowels without completing a school lesson',()=>{
  const ui=open({});
  for (const vowel of 'aeiou'){
    ui.selector('#sound-buttons').handlers.click({target:{closest:()=>({dataset:{sound:vowel}})}});
    assert.ok(ui.selector('#sound-content').innerHTML.includes('短音 '+vowel));
    const guess=(g)=>ui.selector('#sound-content').handlers.click({target:{closest:()=>({dataset:{guess:g},hasAttribute:()=>false})}});
    guess('x');
    assert.match(ui.selector('#phonicsFeedback').textContent,/再听一遍/);
    guess(vowel);
    assert.match(ui.selector('#phonicsFeedback').textContent,/答对了/);
  }
  assert.deepEqual(ui.stored(),{});
});

test('each grade has accurately labelled textbook material and a correct book location',()=>{
  const ui=open({});
  for(const [id,book,unit,page,quote] of [
    ['g1a-hello','一年级上册',1,8,'Good afternoon, class.'],
    ['g1a-bag','一年级上册',3,20,'Don’t worry. Use my pencil.'],
    ['g2a-morning','二年级上册',1,8,'Brush your teeth.'],
    ['g3a-friends','三年级上册',1,10,'I want to make some new friends.'],
    ['g3a-garden','三年级上册',3,26,'It’s a carrot plant.'],
    ['g4a-school','四年级上册',1,10,'James is in the reading room.'],
    ['g4a-polar','四年级上册',3,28,'Polar bears live near the North Pole.'],
    ['g5a-clubs','五年级上册',1,0,'Come and join our clubs'],
    ['g5a-games','五年级上册',2,0,'The dragon dance']
  ]){
    ui.choose(id);
    const card=ui.selector('#textbook').innerHTML;
    assert.ok(card.includes(book)&&card.includes('Unit '+unit)&&card.includes(quote));
    if(page){
      assert.match(card,/课本原文节选/);
      assert.ok(card.includes('第 '+page+' 页'));
    }else{
      assert.match(card,/课本栏目标题/);
      assert.doesNotMatch(card,/第 \d+ 页|课本原文节选/);
    }
  }
  assert.match(ui.selector('#coverage-text').textContent,/课本标题 2 课/);
  ui.choose('g5b-trip');
  assert.match(ui.selector('#textbook').innerHTML,/本课为原创拓展/);
  assert.doesNotMatch(ui.selector('#textbook').innerHTML,/The dragon dance/);
});
