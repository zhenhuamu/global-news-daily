"use strict";
const $=id=>document.getElementById(id);
const units=JSON.parse($('units').textContent);
const grade=$('grade'),term=$('term'),unitSelect=$('unit'),pointSelect=$('point'),lesson=$('lesson');
let route='school';
const element=(tag,value,cls)=>{const e=document.createElement(tag);if(value!==undefined)e.textContent=value;if(cls)e.className=cls;return e};
const currentBook=()=>units.filter(u=>u.grade===Number(grade.value)&&u.term===term.value);
const currentUnit=()=>currentBook().find(u=>String(u.unit)===unitSelect.value);
const addOption=(s,label,value)=>{const opt=element('option',label);opt.value=value;s.append(opt)};
const stateKey='gn-english-sync-v1';
let completed={};
try{const prior=JSON.parse(localStorage.getItem(stateKey));if(prior&&typeof prior==='object'&&!Array.isArray(prior))completed=prior}catch{}
function markDone(id){completed[id]=true;try{localStorage.setItem(stateKey,JSON.stringify(completed))}catch{}}
function voice(text){
  $('audio').textContent='';
  if(!window.speechSynthesis||!window.SpeechSynthesisUtterance){$('audio').textContent='设备不支持朗读，可以直接看英文。';return}
  const u=new SpeechSynthesisUtterance(text);u.lang='en-US';u.rate=.82;
  u.onerror=e=>{if(!['canceled','interrupted'].includes(e.error))$('audio').textContent='声音没能播放，可以直接看英文。'};
  speechSynthesis.cancel();speechSynthesis.speak(u);
}
const defaultBook=(g,t)=>t==='a'?'上海教育出版社新版沪教版 · 2026 秋季参考':g===3?'上海教育出版社《英语（牛津上海版）》（试用本）（三/二）· 2026 春季参考':'上海教育出版社新版沪教版 · 2026 春季参考';
function listBook(){
  const book=currentBook();unitSelect.replaceChildren();
  for(const u of book)addOption(unitSelect,(u.unit===0?'Starter':u.unit===11&&u.grade===2&&u.term==='a'?'复习':'Unit '+u.unit)+' · '+u.title,u.unit);
  $('book').textContent=book[0]?.book||defaultBook(Number(grade.value),term.value);
  $('coverage').textContent=book.length?'本册已开放 '+book.length+' 个教学模块（预备、复习单列），'+book.reduce((n,u)=>n+u.points.length,0)+' 个学习点。':'本册暂未开放可核对的学习点，不使用其他版本填充。';
  listPoints();
}
function listPoints(){
  const u=currentUnit();pointSelect.replaceChildren();
  (u?.points||[]).forEach((p,i)=>addOption(pointSelect,(i+1)+'. '+p.label+' · '+p.page,i));
  route='school';render();
}
function render(){
  if(window.speechSynthesis)window.speechSynthesis.cancel();
  $('audio').textContent='';
  $('school').setAttribute('aria-pressed',String(route==='school'));
  $('extra').setAttribute('aria-pressed',String(route==='extra'));
  lesson.replaceChildren();
  const u=currentUnit(), index=Number(pointSelect.value), point=u?.points[index];
  $('school').disabled=!point;$('extra').disabled=!point;
  if(!point){lesson.append(element('h2','本册待校对'),element('p','暂不把原创练习标作教材同步。可切到已开放的册次。'));return;}
  const [en,correct,x,y]=point[route];
  const key=u.grade+u.term+':'+u.unit+':'+index+':';
  const goodIndex=(Number(u.unit)+index+(route==='extra'?1:0))%3;
  const choices=[x,y];choices.splice(goodIndex,0,correct);
  const grid=element('div',undefined,'unit-panel');
  const visual=element('div',undefined,'visual');const art=element('div',point.art);art.setAttribute('aria-hidden','true');
  visual.append(art,element('span',u.title));
  const body=element('div');
  const label=route==='extra'?'课外拓展 · 原创迁移':point.quote?'课内学习 · 课本短句节选':'课内学习 · 按教材改编';
  const e=element('p',en,'quote');e.lang='en';
  const play=element('button','🔊 听这句','primary');play.type='button';play.onclick=()=>voice(en);
  const details=element('details');details.append(element('summary','看中文意思'),element('p',correct));
  const group=element('div',undefined,'choices');group.setAttribute('role','group');group.setAttribute('aria-label','选择句子的意思');
  const feedback=element('p','');feedback.setAttribute('role','status');
  const meter=element('p','', 'small');
  const setMeter=()=>{meter.textContent='这个学习点：课内'+(completed[key+'school']?'✓':'未完成')+' · 课外'+(completed[key+'extra']?'✓':'未完成')};setMeter();
  choices.forEach((text,i)=>{const b=element('button',text);b.type='button';b.onclick=()=>{group.querySelectorAll('button').forEach(v=>v.classList.remove('good','nope'));const right=i===goodIndex;b.classList.add(right?'good':'nope');if(right){markDone(key+route);setMeter();}feedback.textContent=right?'答对了！'+correct+(/[。！？.!?]$/.test(correct)?'':'。'):'再听一遍，特别留意人数、动作、位置或先后顺序。'};group.append(b)});
  const source=element('p','课本定位：'+point.page+' · ','small');
  const link=element('a','核对来源');link.href=u.source;link.target='_blank';link.rel='noopener noreferrer';source.append(link);
  const activities=element('div',undefined,'nav-actions');
  const switcher=element('button',route==='school'?'做同一学习点的课外拓展':'回到这个学习点的课内');switcher.type='button';switcher.onclick=()=>{route=route==='school'?'extra':'school';render();$(route).focus()};activities.append(switcher);
  if(index<u.points.length-1){
    const next=element('button','下一学习点');next.type='button';
    next.onclick=()=>{pointSelect.value=String(index+1);route='school';render();pointSelect.focus()};activities.append(next);
  }else{
    const book=currentBook(),nextUnit=book[book.indexOf(u)+1];
    if(nextUnit){
      const next=element('button','下一教学模块');next.type='button';
      next.onclick=()=>{unitSelect.value=String(nextUnit.unit);listPoints();unitSelect.focus()};activities.append(next);
    }
  }
  body.append(element('p',label,'green'),element('h2',point.label),source,e,play,details,element('p','听完选出意思：'),group,feedback,element('p','动手说：'+point.task,'small'),meter,activities);
    if(route==='extra'){
    const details=element('details');
    const phonics=/语音|拼读|字母|短元音/.test(point.label);
    const story=/故事|儿歌|阅读|预测|歌谣|诗/.test(point.label);
    const external=phonics?['Oxford Phonics World 2 自然拼读','https://www.oupjapan.co.jp/en/products/detail/63744?language=en','参考短元音主题，用例词听辨中间音。']:story?['British Council 儿童故事','https://learnenglishkids.britishcouncil.org/listen-watch/short-stories','任选短故事，先看画面猜意思，再听一次核对。']:['Cambridge 儿童英语图画练习','https://www.cambridgeenglish.org/exams-and-tests/qualifications/young-learners/paper/starters/preparation/','借用看图说话的方式，请家人换一张相似图片来练。'];
    const a=element('a',external[0]);a.href=external[1];
    details.append(element('summary','课外资料参考'),a,element('p',external[2],'small'));body.append(details);
  }
  grid.append(visual,body);
  // The unit game is separate from the existing per-point exercise and completion keys.
  if(route==='extra'&&u.mission&&window.mountEnglishAdventure){
    const holder=element('section',undefined,'adventure');
    lesson.append(holder);
    window.mountEnglishAdventure(holder,u,voice,element);
    const practice=element('details',undefined,'point-practice');
    practice.append(element('summary','学习点加练：'+point.label),grid);
    lesson.append(practice);
  }else{
    lesson.append(grid);
  }
}
grade.onchange=term.onchange=listBook;
unitSelect.onchange=listPoints;
pointSelect.onchange=()=>{route='school';render()};
$('school').onclick=()=>{route='school';render()};$('extra').onclick=()=>{route='extra';render()};
listBook();
