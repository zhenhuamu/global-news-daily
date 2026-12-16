"use strict";
window.mountEnglishAdventure = (root, unit, voice, make) => {
  const [title, story, gloss, prompt, answer, a, b, explanation, [palette,...props]] = unit.mission;
  // Split only at sentence boundaries; retain any closing quotation mark.
  const lines = story.match(/^(.+?[.!?]["'”’]?)\s+(.+)$/)?.slice(1) || [story];
  const code = unit.grade + unit.term + ':' + unit.unit;
  const storageKey = 'gn-english-missions-v1:' + code;
  const words = answer.trim().split(/\s+/);
  const mixed = words.map((_, i) => words.length - 1 - i);
  if (Number(unit.unit) % 2 === 0 && words.length > 3) mixed.push(mixed.shift());
  const choices = [a,b];
  const correct = (Number(unit.unit) + unit.grade + Number(unit.term==='b')) % 3;
  choices.splice(correct,0,answer);
  let beat = 0, phase = 0, picked = [], passed = false;
  try { passed=localStorage.getItem(storageKey)==='done'; } catch {}
  const node = (tag, value, cls, lang) => {
    const el=make(tag,value,cls);
    if(lang) el.lang=lang;
    return el;
  };
  const btn=(label, action, opts={})=>{
    const el=node('button',label,opts.primary?'primary':undefined,opts.lang);
    el.type='button';el.onclick=action;return el;
  };
  function draw(focus=false){
    root.replaceChildren();
    root.setAttribute('aria-label','原创拓展动画闯关：'+title);
    const heading=node('h2',title);heading.tabIndex=-1;
    const phases=node('ol',undefined,'mission-steps');
    ['看动画','第 1 关 · 选行动','第 2 关 · 拼句'].forEach((label,i)=>{
      const li=node('li',label);
      if(phase===i)li.setAttribute('aria-current','step');
      phases.append(li);
    });
    root.append(node('p','原创拓展 · 动画与闯关  /  '+unit.title,'green'),heading,phases);
    if(passed)root.append(node('p','🏅 本单元已通关，可以再玩一次。','small'));
    const actions=node('div',undefined,'adv-actions');
    const feedback=node('p',undefined,'feedback');feedback.setAttribute('role','status');
    if(phase===0){
      const stage=node('div',undefined,'scene');
      stage.dataset.beat=String(beat);
      stage.dataset.palette=palette;
      const art=node('div',undefined,'scene-art');art.setAttribute('aria-hidden','true');
      art.append(node('span','🐰','scarf-rabbit'),node('span',props[beat],'scene-prop'));
      const bubble=node('div',undefined,'bubble');
      const line=lines[beat];
      bubble.append(node('p','小兔的线索 '+(beat+1)+' / '+lines.length,'small'),node('p',line,'line','en'));
      stage.append(art,bubble);
      root.append(stage);
      const transcript=node('details');
      transcript.append(node('summary','需要帮忙？看两幕的中文大意'),node('p',gloss));
      root.append(transcript);
      actions.append(btn('🔊 听这幕',()=>voice(line)));
      if(beat>0)actions.append(btn('上一幕',()=>{beat--;draw(true)}));
      if(beat<lines.length-1)actions.append(btn('下一幕',()=>{beat++;draw(true);voice(lines[beat])},{primary:true}));
      else actions.append(btn('开始闯关',()=>{phase=1;draw(true)},{primary:true}));
    }else if(phase===1){
      const clues=node('details');
      clues.append(node('summary','回看两条英文线索'),...lines.map(line=>node('p',line,'line','en')));
      const group=node('div',undefined,'choices');group.setAttribute('role','group');group.setAttribute('aria-label','选择小兔该说的话');
      const advance=btn('下一关：拼句',()=>{phase=2;picked=[];draw(true)},{primary:true});advance.hidden=true;
      choices.forEach((choice,i)=>{
        const pick=btn(choice,()=>{
          group.querySelectorAll('button').forEach(v=>v.classList.remove('good','nope'));
          pick.classList.add(i===correct?'good':'nope');
          if(i===correct){
            group.querySelectorAll('button').forEach(v=>{v.disabled=true});
            feedback.textContent='选对了！'+explanation;
            advance.hidden=false;
            advance.focus();
          }else feedback.textContent='还差一点。回看两条线索，找一个同时符合它们的行动。';
        },{lang:'en'});
        group.append(pick);
      });
      root.append(node('h3',prompt),clues,btn('🔊 重听线索',()=>voice(story)),group,feedback);
      actions.append(btn('回到动画',()=>{phase=0;beat=0;draw(true)}),advance);
    }else if(phase===2){
      const line=node('p','还没有选词','word-answer','en');line.setAttribute('aria-live','polite');
      const bank=node('div',undefined,'word-bank');bank.setAttribute('role','group');bank.setAttribute('aria-label','可选词块');
      const tileFor=new Map();
      const undo=btn('撤回一个词',()=>{const i=picked.pop();refresh();tileFor.get(i)?.focus()});
      const reset=btn('清空',()=>{picked=[];refresh();bank.querySelector('button')?.focus()});
      const check=btn('检查句子',()=>{
        const sentence=picked.map(i=>words[i]).join(' ');
        if(sentence!==answer){feedback.textContent='这些词都能用上，再想一想先说谁、接着说什么。';return}
        try{localStorage.setItem(storageKey,'done')}catch{}
        passed=true;phase=3;draw(true);
      },{primary:true});
      function refresh(){
        line.textContent=picked.length?picked.map(i=>words[i]).join(' '):'还没有选词';
        if(picked.length)line.lang='en';else line.removeAttribute('lang');
        for(const [i,tile] of tileFor)tile.disabled=picked.includes(i);
        undo.disabled=reset.disabled=!picked.length;check.disabled=picked.length!==words.length;
        feedback.textContent='';
      }
      mixed.forEach(i=>{
        const tile=btn(words[i],()=>{
          if(picked.includes(i))return;
          picked.push(i);refresh();
          (mixed.map(x=>tileFor.get(x)).find(v=>!v.disabled)||check).focus();
        },{lang:'en'});
        tileFor.set(i,tile);bank.append(tile);
      });
      root.append(node('h3','把刚才的回应拼成一句话'),node('p','点词块排序；需要时可以再听句子。'),line,bank,feedback);
      actions.append(btn('🔊 听正确句',()=>voice(answer)),undo,reset,check);refresh();
    }else{
      const win=node('div',undefined,'badge-win');
      win.append(node('h3','🏅 恭喜，任务完成！'),node('p',answer,'line','en'),node('p','试试不看屏幕说一遍，再换一个词，编出自己的句子。'));
      root.append(win);
      actions.append(btn('🔊 听一遍',()=>voice(answer)),btn('再玩一次',()=>{phase=0;beat=0;picked=[];draw(true)}));
    }
    root.append(actions);if(focus)heading.focus();
  }
  draw();
};
