"use strict";
const bunnyScenes=[
{pos:'search',label:'找球中',en:'Where is my ball?',zh:'我的球在哪里？'},
{pos:'on',label:'在桌面上',en:'It is on the table.',zh:'它在桌子上面。'},
{pos:'in',label:'进箱子啦',en:'Now it is in the box.',zh:'现在它在箱子里面。'},
{pos:'under',label:'找到啦',en:'Look! It is under the table.',zh:'看！它在桌子下面。'}
];
const bunnyQuestions=[
{pos:'on',label:'仔细看球',prompt:'看图选一句：球在哪里？',options:['It is under the table.','It is on the table.','It is in the box.'],right:1,nudge:'球碰着桌面，不在桌腿之间。',why:'on the table = 在桌子上面。'},
{pos:'none',label:'这关用耳朵',prompt:'听一句，再选对它的意思。',listen:'It is in the box.',options:['球在桌面上。','球在桌子下面。','球在箱子里面。'],right:2,nudge:'再听一遍，留意 in 和 box。',why:'in the box = 在箱子里面。'},
{pos:'under',label:'仔细看球',prompt:'补完句子：It is ___ the table.',options:['under','on','in'],right:0,nudge:'看桌面和球，谁在上面？',why:'under the table = 在桌子下面。'}
];
// Curriculum data contains only authored text; UI values are still escaped before markup.
const $ = (selector) => document.querySelector(selector);
const escapeMarkup = (value) => String(value).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'","&#39;");
const authored = JSON.parse($('#course-data').textContent);
const bunny = {
  id:'g2a-room', grade:2, term:'a', title:'小兔找球', topic:'My room · 房间里的方位',
  goal:'用 in、on、under 说清楚球的位置，再试着问 Where is the ball?',
  words:[['on the table','桌子上面','on'],['in the box','箱子里面','in'],['under the table','桌子下面','under'],['Where is the ball?','球在哪里？','search']],
  scenes:bunnyScenes, questions:bunnyQuestions
};
const curriculum = [...authored];
curriculum.splice(curriculum.findIndex(l => l.id === 'g2a-morning') + 1, 0, bunny);
const lookup = new Map(curriculum.map(l => [l.id,l]));
const key = 'global-news-bunny-learning-v1';
const empty = () => ({active:bunny.id,last:{},resume:{},complete:{}});
function loadProgress(){
  try {
    const saved = JSON.parse(localStorage.getItem(key));
    if (!saved || typeof saved !== 'object') return empty();
    const result = empty();
    if(lookup.has(saved.active)) result.active=saved.active;
    for(const id of lookup.keys()){
      if (saved.complete?.[id] === true) result.complete[id]=true;
      const r=saved.resume?.[id];
      if(r && typeof r==='object') result.resume[id]=r;
    }
    for (const lesson of curriculum) {
      const book=lesson.grade+lesson.term, candidate=lookup.get(saved.last?.[book]);
      if(candidate && candidate.grade+candidate.term===book) result.last[book]=candidate.id;
    }
    return result;
  }catch{return empty()}
}
const state=loadProgress();
const activeFromLink = new URLSearchParams(location.search).get('lesson');
let active=lookup.get(activeFromLink) || lookup.get(state.active) || bunny;
let tab=0,scene=0,q=0,won=false,done=false,wrong=-1;
const rail=$('#rail'),content=$('#content'),stage=$('#stage'),label=$('#stagelabel'),status=$('#audio-status');
const grade=$('#grade'),term=$('#term'),lessonSelect=$('#lesson'),courseList=$('#course-list');
const gradeNames=['','一年级','二年级','三年级','四年级','五年级'];
const speechAvailable=()=> Boolean(window.speechSynthesis && window.SpeechSynthesisUtterance);
function speak(s){
  status.textContent='';
  if(!speechAvailable()){status.textContent='当前浏览器不支持朗读，可以看屏幕上的英文。';return}
  const synth=window.speechSynthesis;
  synth.cancel();
  const u=new SpeechSynthesisUtterance(s);u.lang='en-US';u.rate=.8;
  const v=synth.getVoices().find(x=>x.lang==='en-US'&&x.localService);
  if(v)u.voice=v;
  u.onerror=event=>{if(!['canceled','interrupted'].includes(event.error))status.textContent='朗读未能播放，请检查声音设置，或展开英文文字。'};
  synth.speak(u);
}
function stopAudio(){status.textContent='';if(speechAvailable())window.speechSynthesis.cancel()}
function save(){
  state.active=active.id;
  state.last[active.grade+active.term]=active.id;
  state.resume[active.id]={tab,scene,q,won,done};
  try{localStorage.setItem(key,JSON.stringify(state))}
  catch{$('#local-note').textContent='当前浏览器不允许保存进度；本次仍可学习，关闭后不会保留。'}
}
function restore(){
  const v=state.resume[active.id]||{};
  const bound=(x,max)=>Number.isInteger(x)&&x>=0&&x<max?x:0;
  tab=bound(v.tab,3);scene=bound(v.scene,active.scenes.length);q=bound(v.q,3);
  won=v.won===true;done=v.done===true && state.complete[active.id]===true;wrong=-1;
}
function bookLessons(){return curriculum.filter(l=>l.grade===active.grade&&l.term===active.term)}
function renderCourse(){
  const book=bookLessons(), count=book.filter(l=>state.complete[l.id]).length;
  grade.value=active.grade;term.value=active.term;
  const bookLabel=gradeNames[active.grade]+(active.term==='a'?'上学期':'下学期');
  $('#course-scope').textContent=bookLabel+(active.term==='a'?' · 教材主题':' · 主题拓展');
  $('#progress-text').textContent='已完成 '+count+' / '+book.length+' 课';
  $('#progress-bar').max=book.length;$('#progress-bar').value=count;
  lessonSelect.innerHTML=book.map((l,i)=>'<option value="'+l.id+'">'+(i+1)+'. '+escapeMarkup(l.title)+(state.complete[l.id]?'（已完成）':'')+'</option>').join('');
  lessonSelect.value=active.id;
  courseList.innerHTML=book.map(l=>'<li><button type="button" data-lesson="'+l.id+'"'+(l.id===active.id?' aria-current="true"':'')+'>'+escapeMarkup(l.title)+'</button> <small>'+(state.complete[l.id]?'已完成':state.resume[l.id]?'可继续':'未开始')+'</small></li>').join('');
  $('#lesson-title').textContent=active.title;$('#topic').textContent=active.topic;$('#goal').textContent=active.goal;
}
function select(id,focus=false){
  if(!lookup.has(id))return;
  stopAudio();active=lookup.get(id);restore();renderCourse();render(focus);
  const url=new URL(location.href);url.searchParams.delete('lesson');if(url.href!==location.href)history.replaceState(null,'',url);
}
function selectBook(){
  const book=curriculum.filter(l=>l.grade===Number(grade.value)&&l.term===term.value);
  const previous=state.last[grade.value+term.value];
  const next=book.find(l=>l.id===previous)||book.find(l=>!state.complete[l.id])||book[0];
  if(next)select(next.id);
}
function visual({pos='search',label:text='',art=''},play=false){
  const isBunny=active===bunny, svg=stage.querySelector('svg');
  stage.dataset.pos=pos;label.textContent=text;
  if(isBunny)svg.removeAttribute('hidden');else svg.setAttribute('hidden','');
  svg.querySelector('title').textContent='小兔找球：'+text;
  $('#scene-board').hidden=isBunny;
  $('#scene-prop').textContent=art;$('#scene-bg').textContent=active.backdrop||'';
  stage.classList.remove('play');if(play){void stage.offsetWidth;stage.classList.add('play')}
}
function lessonQuestions(){
  if (active===bunny) return active.questions;
  const [first,second,third]=active.words;
  const correctPos=(Number(active.id.charCodeAt(active.id.length-1))+active.grade)%3;
  const hearing=[first[1],second[1],third[1]];
  const quiz = active.challenge;
  const options = quiz.choices.slice();
  options.splice(correctPos,0,options.shift());
  const selected=active.scenes[3];
  return [
    {label:'先读一句',art:selected.art,prompt:'根据故事选意思。',quote:selected.en,options:[active.scenes[1].zh,selected.zh,active.scenes[0].zh],right:1,nudge:'留意句子里最后发生的事情。',why:selected.zh},
    {label:'这关用耳朵',art:'🎧',prompt:'听一听，选对意思。',listen:second[0],options:hearing,right:1,nudge:'可以慢慢再听一次，也能展开英文。',why:second[0]+' = '+second[1]+'。'},
    {label:'用到生活里',art:active.backdrop,prompt:quiz.prompt,options,right:correctPos,nudge:'回想动画，哪句和这个场景最相符？',why:quiz.explanation}
  ];
}
function render(focus=false){
  const h=escapeMarkup;rail.querySelectorAll('button').forEach((b,i)=>i===tab?b.setAttribute('aria-current','step'):b.removeAttribute('aria-current'));
  if(tab===0){
    const s=active.scenes[scene];visual(s,true);
    content.innerHTML='<p class="eyebrow">场景 '+(scene+1)+' / '+active.scenes.length+'</p><h2 tabindex="-1">看动画</h2><p class="en" lang="en">'+h(s.en)+'</p><details><summary>看看中文</summary><p>'+h(s.zh)+'</p></details><div class="row"><button class="plain" data-act="line">🔊 听这句</button><button class="primary" data-act="next-scene">'+(scene===active.scenes.length-1?'去学词句':'下一幕')+'</button>'+(scene>0?'<button class="plain" data-act="prev-scene">上一幕</button>':'')+'</div><p class="hint">先看场景猜一猜，再听一遍。</p>';
  }else if(tab===1){
    visual(active===bunny?{pos:'in',label:'箱子里面'}:{art:active.scenes[1].art,label:'词句小卡'});
    content.innerHTML='<p class="eyebrow">词句小卡</p><h2 tabindex="-1">点一点，跟着说</h2><div class="words">'+active.words.map(([en,zh],i)=>'<button class="plain" data-word-index="'+i+'"><span lang="en">'+h(en)+'</span><small>'+h(zh)+'</small></button>').join('')+'</div><p class="gloss">'+(active.grade<3?'不用抄写，先试着跟读，再从卡片里挑一个说给家长。':'跟读后，试着换一个人、物品或地点，再说完整一句。')+'</p><div class="row"><button class="primary" data-act="start-quiz">开始闯关</button></div>';
  }else if(done){
    const next=bookLessons()[bookLessons().indexOf(active)+1];
    visual({pos:'under',art:'🏅',label:'三关通关'},true);
    content.innerHTML='<p class="eyebrow">3 / 3 已完成</p><h2 tabindex="-1">'+(active===bunny?'小兔找到球啦！':'三关都通过啦！')+'</h2><p class="result-check">本课练习已完成。'+(active===bunny?'换个位置，问家长：Where is the ball?':'用自己的话说一句这节课学到的英语。')+'</p><div class="row">'+(next?'<button class="primary" data-act="next-lesson">下一课</button>':'')+'<button class="plain" data-act="replay">再玩一次</button><button class="plain" data-act="back-story">重看动画</button></div>';
  }else{
    const x=lessonQuestions()[q];
    visual(active===bunny&&won&&q===1?{pos:'in',label:'在箱子里面'}:x);
    content.innerHTML='<p class="eyebrow">第 '+(q+1)+' / 3 关</p><h2 tabindex="-1">'+h(x.prompt)+'</h2>'+(x.quote?'<p class="en" lang="en">'+h(x.quote)+'</p>':'')+(x.listen?'<div class="row"><button class="plain" data-act="listen">🔊 听题</button></div><details><summary>设备没声音？看英文题目</summary><p lang="en">'+h(x.listen)+'</p></details>':'')+'<div class="options">'+x.options.map((v,i)=>'<button class="pick" '+(/^[A-Za-z]/.test(v)?'lang="en" ':'')+'data-opt="'+i+'"'+(won&&i===x.right?' data-choice="right"':wrong===i?' data-choice="wrong"':'')+'>'+h(v)+'</button>').join('')+'</div><p id="feedback" class="feedback" role="status">'+(won?'答对了！'+h(x.why):wrong>=0?'再试试。'+h(x.nudge):'')+'</p><button class="primary" data-act="advance" '+(won?'':'hidden')+'>'+(q===2?'完成课堂':'下一关')+'</button>';
  }
  save();if(focus)content.querySelector('h2').focus({preventScroll:true});
}
function change(t){tab=t;stopAudio();render(true)}
grade.addEventListener('change',selectBook);term.addEventListener('change',selectBook);
lessonSelect.addEventListener('change',()=>select(lessonSelect.value));
courseList.addEventListener('click',e=>{const b=e.target.closest('[data-lesson]');if(b){select(b.dataset.lesson,true);lessonSelect.focus()}});
rail.addEventListener('click',e=>{const b=e.target.closest('[data-tab]');if(b)change(Number(b.dataset.tab))});
content.addEventListener('click',e=>{
  const b=e.target.closest('button');if(!b)return;
  const a=b.dataset.act;
  if(b.dataset.wordIndex!==undefined){
    const i=Number(b.dataset.wordIndex),[en,zh,pos]=active.words[i];
    visual({pos,label:zh,art:active.scenes[Math.min(i+1,3)].art},true);speak(en);return;
  }
  if(b.dataset.opt!==undefined){
    if(won)return;
    const x=lessonQuestions()[q], selected=Number(b.dataset.opt);
    if(selected===x.right){won=true;wrong=-1;}
    else wrong=selected;
    // Do not replace the clicked button: keep keyboard focus while announcing feedback.
    content.querySelectorAll('.pick').forEach(v=>delete v.dataset.choice);
    b.dataset.choice=won?'right':'wrong';
    $('#feedback').textContent=won?'答对了！'+x.why:'再试试。'+x.nudge;
    if(won){
      content.querySelector('[data-act=advance]').hidden=false;
      if(active===bunny && q===1)visual({pos:'in',label:'在箱子里面'},true);
    }
    save();return;
  }
  if(a==='line')speak(active.scenes[scene].en);
  if(a==='listen')speak(lessonQuestions()[q].listen);
  if(a==='next-scene'){if(scene<active.scenes.length-1){scene++;render(true);speak(active.scenes[scene].en)}else change(1)}
  if(a==='prev-scene'){stopAudio();scene--;render(true)}
  if(a==='start-quiz'){change(2)}
  if(a==='replay'){q=0;won=false;done=false;wrong=-1;change(2)}
  if(a==='back-story'){scene=0;change(0)}
  if(a==='next-lesson'){const book=bookLessons();select(book[book.indexOf(active)+1]?.id,true)}
  if(a==='advance'&&won){
    stopAudio();
    if(q<2){q++;won=false;wrong=-1;}
    else{done=true;state.complete[active.id]=true;}
    render(true);renderCourse();
  }
});
restore();renderCourse();render();
