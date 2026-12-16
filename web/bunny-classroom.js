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
// Short quotations checked against the corresponding Shanghai Education Publishing House book previews;
// page numbers below are printed page numbers, not the PDF viewer's page indices.
const textbook = {
  'g1a-hello':{unit:1,page:8,part:'Talking time',en:'Good afternoon, class.',zh:'同学们，下午好。',task:'家长扮老师，孩子扮学生。先在下午问好，然后换成早晨，看看该改哪个词。',note:'早上用 morning，下午用 afternoon。',extra:'Oxford Owl 分级阅读',href:'https://home.oxfordowl.co.uk/reading/free-ebooks/',family:'找一本开学主题的图画小书，指着人物轮流问好。',source:'https://www.scribd.com/document/1050147282/'},
  'g1a-bag':{unit:3,page:20,part:'Talking time',en:'Don’t worry. Use my pencil.',zh:'别担心。用我的铅笔吧。',task:'家长假装忘带铅笔，孩子听完原句，把自己的铅笔递过去。再换成橡皮试一遍。',note:'把 pencil 换成 eraser，就成了请别人用自己的橡皮。',extra:'Cambridge Starters 图画词汇册',href:'https://www.cambridgeenglish.org/images/351849-pre-a1-starters-wordlist-picture-book.pdf',family:'用图画词汇册玩「听词找文具」。',source:'https://www.scribd.com/document/1050147282/'},
  'g3a-friends':{unit:1,page:10,part:'Talking time',en:'I want to make some new friends.',zh:'我想交一些新朋友。',task:'说一个自己的开学目标，再说一件能帮助你实现目标的小事。',note:'I want to 后面接动作。可以说想在周五邀请一位同学一起读书。',extra:'Oxford Owl 分级阅读',href:'https://home.oxfordowl.co.uk/reading/free-ebooks/',family:'读完交朋友的小故事，说出主人公想做什么，又采取了什么行动。',source:'https://www.scribd.com/document/1077733018/'},
  'g3a-garden':{unit:3,page:26,part:'Talking time',en:'It’s a carrot plant.',zh:'这是一株胡萝卜。',task:'给两种你见过的植物画卡片。家长指着卡片问，孩子先说名称，再补一句它的特征。',note:'可以先用 It’s a/an… 说是什么，再用颜色、叶子或大小描述。',extra:'British Council 短故事',href:'https://learnenglishkids.britishcouncil.org/listen-watch/short-stories',family:'练习从画面找线索，不只猜词；找到后再用一句英语描述。',source:'https://www.scribd.com/document/1077733018/'},
  'g4a-school':{unit:1,page:10,part:'Talking time',en:'James is in the reading room.',zh:'詹姆斯在阅览室里。',task:'画两个校园地点。先请家长找詹姆斯，再换一个人物和地点，让家长跟着你的提示去找。',note:'用 in 指室内空间；说自己学校的位置时，再补一个楼层或参照物。',extra:'Cambridge Starters 看图口语',href:'https://www.cambridgeenglish.org/exams-and-tests/qualifications/young-learners/paper/starters/preparation/',family:'借用看图问答形式，自己画校园平面图，不必练考试套题。',source:'https://www.scribd.com/document/1068243842/'},
  'g4a-polar':{unit:3,page:28,part:'Reading time',en:'Polar bears live near the North Pole.',zh:'北极熊生活在北极附近。',task:'先用原句回答北极熊住在哪里，再在纸质课文里找一条它能做什么的证据。',note:'课本区分栖息地和能力。记录时用两个短句，不把自己的猜测写成课文信息。',extra:'Oxford Owl 分级阅读',href:'https://home.oxfordowl.co.uk/reading/free-ebooks/',family:'另选动物非虚构读物，做同样的「住在哪里／会做什么」两栏卡。',source:'https://www.scribd.com/document/1068243842/'},
  'g5a-clubs':{unit:1,part:'Fun time',kind:'heading',en:'Come and join our clubs',zh:'来加入我们的社团吧',task:'回到课本 Fun time 看招新海报，找出一个社团名称和一条参加理由，再自己做一张迷你海报。',note:'可以用 I’m going to… 写计划，再补一句自己的理由；这不是课本正文。',extra:'British Council 儿童英语',href:'https://learnenglishkids.britishcouncil.org/',family:'参考情境对话做社团招新角色扮演，一人介绍，一人问细节。',source:'https://julebu.co/course-packs/y1kiiivkf6witfwtr4umeohp/'},
  'g5a-games':{unit:2,part:'Story time',kind:'heading',en:'The dragon dance',zh:'舞龙',task:'回到课本 Story time，找出舞龙时两个人怎样配合，再用 First… Then… 讲一个你玩过的传统游戏。',note:'课本标题讲舞龙；本站动画里的跳格子是另一个例子，用来练习说明规则。',extra:'British Council《The Great Race》',href:'https://learnenglishkids.britishcouncil.org/listen-watch/short-stories/great-race',family:'参考故事后的排序任务，给自己的游戏步骤做三张顺序卡。',source:'https://julebu.co/course-packs/y1kiiivkf6witfwtr4umeohp/'},
  'g2a-morning':{unit:1,page:8,part:'Talking time',en:'Brush your teeth.',zh:'刷牙。',task:'听完做出动作，再用自己的话说下一件早晨要做的事。',note:'可以用 I 开头说自己的动作，比如说自己要洗脸。',extra:'Oxford Owl 分级阅读',href:'https://home.oxfordowl.co.uk/reading/free-ebooks/',family:'找一本讲日常生活的入门小书，看图说一个早晨的动作。'},
  'g2a-room':{unit:2,page:14,part:'Talking time',en:'Where’s my ball?',zh:'我的球在哪里？',task:'拿一个球藏起来。孩子先用原句找球，再用 in、on 或 under 回答。',note:'回答要和球的真实位置一致。看到球在盒子里，可以说 It’s in the box.',extra:'Cambridge Starters 图画词汇册',href:'https://www.cambridgeenglish.org/images/351849-pre-a1-starters-wordlist-picture-book.pdf',family:'挑一张有家具的图，请孩子指物回答位置。'},
  'g2a-way':{unit:3,page:19,part:'Rhyme time',en:'I go to school by bus.',zh:'我坐公交车去上学。',task:'如果今天是走路上学，你该换掉哪一部分？',note:'保留 I go to school，把交通方式换成 on foot。',extra:'British Council 故事听力',href:'https://learnenglishkids.britishcouncil.org/listen-watch/short-stories/great-race',family:'借用故事里的先后顺序练法：排三张自己的上学路线图，再说出接下来的交通方式。'},
  'g2a-sport':{unit:4,page:27,part:'Talking time',en:'Let’s play football.',zh:'我们一起踢足球吧。',task:'把 football 换成你和家人今天想玩的球类。',note:'这里 Let’s 用来邀请别人一起做，可以换成 play basketball。',extra:'Cambridge Starters 看图口语',href:'https://www.cambridgeenglish.org/exams-and-tests/qualifications/young-learners/paper/starters/preparation/',family:'用看图问答的方式指认运动，但不用背考纲。'},
  'g2a-sky':{unit:5,page:32,part:'Story time',en:'The sun comes up.',zh:'太阳升起来了。',task:'画一张早晨的天空，再画一张夜晚的天空，用英语说出不同的事物。',note:'早晨可以指着太阳说 sun，夜里可以指着月亮说 moon。',extra:'British Council 看图听故事',href:'https://learnenglishkids.britishcouncil.org/listen-watch/short-stories',family:'找一篇喜欢的短故事，先看图预测，再用一句自己的英语说画面。'}
};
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
const empty = () => ({complete:{}});
function loadProgress(){
  try {
    const saved=JSON.parse(localStorage.getItem(key));
    const result=empty();
    for(const id of lookup.keys()){
      if(saved?.complete?.[id]===true)result.complete[id]=true;
    }
    return result;
  }catch{return empty()}
}
const state=loadProgress();
// Always enter through the first lesson of 2A; old shortcut URLs and positions don't override it.
const firstLesson=curriculum.find(lesson=>lesson.grade===2&&lesson.term==='a')||curriculum[0];
let active=firstLesson;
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
  try{localStorage.setItem(key,JSON.stringify(state))}
  catch{$('#local-note').textContent='当前浏览器不允许保存完成标记；本次仍可学习。'}
}
function resetLesson(){tab=0;scene=0;q=0;won=false;done=false;wrong=-1}
function bookLessons(){return curriculum.filter(l=>l.grade===active.grade&&l.term===active.term)}
function renderCourse(){
  const book=bookLessons(), count=book.filter(l=>state.complete[l.id]).length;
  grade.value=active.grade;term.value=active.term;
  const bookLabel=gradeNames[active.grade]+(active.term==='a'?'上学期':'下学期');
  $('#course-scope').textContent=bookLabel+(active.term==='a'?' · 教材主题':' · 主题拓展');
  $('#progress-text').textContent='已完成 '+count+' / '+book.length+' 课';
  const samples=book.filter(l=>textbook[l.id]&&!textbook[l.id].kind).length;
  const headings=book.filter(l=>textbook[l.id]?.kind==='heading').length;
  $('#coverage-text').textContent='课本短句 '+samples+' 课'+(headings?' · 课本标题 '+headings+' 课':'')+' · 仅拓展 '+(book.length-samples-headings)+' 课';
  $('#progress-bar').max=book.length;$('#progress-bar').value=count;
  lessonSelect.innerHTML=book.map((l,i)=>'<option value="'+l.id+'">'+(i+1)+'. '+escapeMarkup(l.title)+(textbook[l.id]?.kind==='heading'?' · 课本标题':textbook[l.id]?' · 课本短句':' · 仅拓展')+(state.complete[l.id]?'（已完成）':'')+'</option>').join('');
  lessonSelect.value=active.id;
  courseList.innerHTML=book.map(l=>'<li><button type="button" data-lesson="'+l.id+'"'+(l.id===active.id?' aria-current="true"':'')+'>'+escapeMarkup(l.title)+'</button> <small>'+(state.complete[l.id]?'已完成':'未完成')+'</small></li>').join('');
  renderTextbook();
  $('#lesson-title').textContent=active.title;$('#topic').textContent=active.topic;$('#goal').textContent=active.goal;
}
function renderTextbook(){
  const card=$('#textbook'), x=textbook[active.id], h=escapeMarkup;
  if(!x){
    card.innerHTML='<h3>本课为原创拓展</h3><p>暂未加入可核对的课本原句，不当作教材同步内容。</p>';
    return;
  }
  const titleOnly=x.kind==='heading';
  const book=gradeNames[active.grade]+(active.term==='a'?'上册':'下册');
  const location='上海教育出版社《英语（'+book+'）》· Unit '+x.unit+ (x.page ? ' · 第 '+x.page+' 页' : '')+' · '+h(x.part);
  const provenance=x.source?'<a href="'+h(x.source)+'">核对来源</a>':'<a href="https://www.sh.smartedu.cn/">教材配套资源入口</a>';
  card.innerHTML='<p class="eyebrow">先读课本</p><h3>'+(titleOnly?'课本栏目标题':'课本原文节选')+'</h3><p>'+location+' · '+provenance+'</p>'+(titleOnly?'<p>目前只核对到栏目标题，正文和页码请以纸质课本为准。</p>':'')+'<blockquote lang="en">'+h(x.en)+'</blockquote><button type="button" class="plain" data-textbook-audio>'+(titleOnly?'🔊 听标题':'🔊 听课本这句')+'</button><details><summary>查看中文意思</summary><p>'+h(x.zh)+'</p></details><div class="practice"><p><strong>跟读后试一试：</strong>'+h(x.task)+'</p><details><summary>看看提示</summary><p>'+h(x.note)+'</p></details></div><details><summary>同主题的课外延伸</summary><p><a href="'+h(x.href)+'">'+h(x.extra)+'</a>：'+h(x.family)+'</p></details>';
}
$('#textbook').addEventListener('click',event=>{
  if(event.target.closest('[data-textbook-audio]')&&textbook[active.id])speak(textbook[active.id].en);
});
function select(id,focus=false){
  if(!lookup.has(id))return;
  stopAudio();active=lookup.get(id);resetLesson();renderCourse();render(focus);
}
function selectBook(){
  const first=curriculum.find(l=>l.grade===Number(grade.value)&&l.term===term.value);
  if(first)select(first.id);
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
  if(focus)content.querySelector('h2').focus({preventScroll:true});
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
    return;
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
    else{done=true;state.complete[active.id]=true;save();}
    render(true);renderCourse();
  }
});
renderCourse();render();
// A restored back/forward page should start at the same point as a new visit.
window.addEventListener('pageshow',event=>{if(event.persisted)select(firstLesson.id)});

// Short-vowel practice is optional and does not affect the school lesson or completion marks.
const shortVowels={
  a:{ipa:'/æ/',examples:['jam','wax'],test:'rag'},
  e:{ipa:'/ɛ/',examples:['web','jet'],test:'peg'},
  i:{ipa:'/ɪ/',examples:['fin','mix'],test:'lid'},
  o:{ipa:'/ɑ/ 或 /ɒ/',examples:['fox','dot'],test:'mop'},
  u:{ipa:'/ʌ/',examples:['mud','cup'],test:'tub'}
};
const soundButtons=$('#sound-buttons'), soundContent=$('#sound-content');
let vowel='a';
function renderSound(){
  const item=shortVowels[vowel];
  soundButtons.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.sound===vowel)));
  const examples=item.examples.map((word,i)=>'<button type="button" class="plain" data-example="'+i+'" lang="en" aria-label="Listen to '+word+'">'+word[0]+'<span class="letter">'+word[1]+'</span>'+word.slice(2)+'</button>').join(' ');
  soundContent.innerHTML='<p><strong>短音 '+vowel+' '+item.ipa+'</strong>。点例词听整词，不读字母名称当作发音。</p><p>'+examples+'</p><div class="practice"><button type="button" class="plain" data-sound-test>🔊 听新词</button><p>中间的元音字母是哪一个？</p><div class="attempt" role="group" aria-label="选择听到的元音字母">'+Object.keys(shortVowels).map(x=>'<button type="button" class="plain" data-guess="'+x+'">'+x+'</button>').join('')+'</div><p id="phonicsFeedback" role="status"></p><details><summary>设备没声音？看新词</summary><p lang="en">'+item.test+'</p></details></div>';
}
soundButtons.addEventListener('click',e=>{
  const b=e.target.closest('[data-sound]');if(b&&Object.hasOwn(shortVowels,b.dataset.sound)){stopAudio();vowel=b.dataset.sound;renderSound()}
});
soundContent.addEventListener('click',e=>{
  const b=e.target.closest('button');if(!b)return;
  const item=shortVowels[vowel];
  if(b.dataset.example!==undefined)speak(item.examples[Number(b.dataset.example)]);
  if(b.hasAttribute('data-sound-test'))speak(item.test);
  if(b.dataset.guess!==undefined)$('#phonicsFeedback').textContent=b.dataset.guess===vowel?'答对了！'+item.test+' 中间是 '+vowel+'。':'再听一遍，对比刚才两个例词的中间音。';
});
renderSound();
