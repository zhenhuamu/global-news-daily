/* Deterministic, offline course experiments. No network access or dynamic code execution. */
(() => {
  const fail = (message) => { throw new Error(message); };
  const list = (x, name) => Array.isArray(x) && x.length <= 100 ? x : fail(name + " 必须是长度不超过 100 的数组。");
  const obj = (x, name) => x && typeof x === "object" && !Array.isArray(x) ? x : fail(name + " 必须是对象。");
  const str = (x, name) => typeof x === "string" && x.trim() ? x.trim() : fail(name + " 必须是非空字符串。");
  const bool = (x, name) => typeof x === "boolean" ? x : fail(name + " 必须是 true 或 false。");
  const ratio = (a,b) => b ? +(a/b).toFixed(4) : 0;

  function documents(items) {
    const seen = new Set();
    return list(items, "资料").map((d) => {
      obj(d,"资料条目");
      const id = str(d.id,"资料编号");
      if (seen.has(id)) fail("资料编号重复：" + id);
      seen.add(id);
      return {id, text:str(d.text,"资料原文")};
    });
  }

  function grounding(x) {
    obj(x,"输入");
    const source = new Map(documents(x.sources).map(d => [d.id,d.text]));
    return list(x.claims,"claims").map(c=>{
      obj(c,"结论");
      const evidence=source.get(str(c.source,"出处编号")), quote=str(c.quote,"逐字摘录");
      return {结论:str(c.claim,"结论"),核对:!evidence?"找不到此出处":evidence.includes(quote)?"摘录存在；结论是否成立仍须人工复核":"原文找不到这段摘录"};
    });
  }

  function clean(items) {
    const result=[], rejected=[], duplicate=[], seen=new Set();
    const rows=list(items,"新闻记录");
    for (const [i,row] of rows.entries()) {
      let title, url;
      try {
        obj(row,"新闻");
        title=str(row.title,"title");
        const raw=str(row.url,"url");
        if (/\s/.test(row.url) || !/^https:\/\//i.test(raw)) fail("只接受无空格的 HTTPS 链接。");
        try { url=new URL(raw); } catch { fail("url 不是有效链接。"); }
        if (url.protocol!=="https:" || url.username || url.password) fail("只接受不含账号信息的 HTTPS 链接。");
      } catch (error) { rejected.push({序号:i+1,原因:error.message}); continue; }
      url.hash="";
      if (seen.has(url.href)) { duplicate.push(i+1); continue; }
      seen.add(url.href); result.push({title,url:url.href});
    }
    return {输入:rows.length,保留:result,重复序号:duplicate,拒收:rejected};
  }

  function confusion(x) {
    obj(x,"输入");
    const actual=list(x.actual,"actual"), predicted=list(x.predicted,"predicted");
    if (!actual.length || actual.length!==predicted.length || [...actual,...predicted].some(v=>v!==0&&v!==1)) {
      fail("两个数组须非空、等长，且只含数字 0 或 1。");
    }
    let tp=0,fp=0,fn=0,tn=0;
    actual.forEach((a,i)=>{const p=predicted[i];if(a){if(p)tp++;else fn++;}else if(p)fp++;else tn++;});
    return {TP:tp,FP:fp,FN:fn,TN:tn,准确率:ratio(tp+tn,actual.length),精确率:ratio(tp,tp+fp),召回率:ratio(tp,tp+fn),F1:ratio(2*tp,2*tp+fp+fn),备注:"分母为零的指标按 0 显示；0.75 表示 75%。"};
  }

  function contract(x) {
    obj(x,"输入");const source=str(x.source,"source"), r=x.response;
    if (!r || Array.isArray(r) || typeof r!=="object" || Object.keys(r).length!==3 ||
        typeof r.summary!=="string" || !r.summary.trim() || typeof r.unknown!=="boolean" ||
        !Array.isArray(r.evidence) || r.evidence.length>100 || r.evidence.some(v=>typeof v!=="string" || !v.trim()) ||
        (!r.unknown && !r.evidence.length)) {
      return {状态:"结构不合格",说明:"需要非空 summary、字符串数组 evidence 与布尔 unknown；unknown=false 时至少给一条证据。"};
    }
    const missing=r.evidence.filter(v=>!source.includes(v));
    return missing.length?{状态:"证据不合格",缺失摘录:missing}:{状态:"通过结构及逐字核对",备注:"仍不能保证 summary 的结论正确。"};
  }

  function retrieve(x) {
    obj(x,"输入");const terms=[...new Set(str(x.query,"query").toLowerCase().split(/\s+/))];
    if(!Number.isInteger(x.topK)||x.topK<1||x.topK>20) fail("topK 必须是 1 到 20 的整数。");
    const rows=documents(x.docs).map((d,i)=>{
      const matched=terms.filter(t=>d.text.toLowerCase().includes(t));
      return {...d,matched,score:matched.length,position:i};
    }).filter(d=>d.score>0).sort((a,b)=>b.score-a.score||a.position-b.position).slice(0,x.topK);
    return {命中:rows.map(({position,...d})=>d),说明:rows.length?"得分是命中词数，不代表事实可信。":"没有词面匹配。可改写关键词，不应据此断言事实不存在。"};
  }

  function replay(events) {
    let id=0,state="idle",value="",waiting=false;
    const trace=list(events,"事件").map((e,i)=>{
      obj(e,"事件");
      if (!Number.isInteger(e.id)||e.id<1) fail("请求 id 必须是正整数。");
      let note="";
      if(e.event==="submit"){
        if(e.id<=id) fail("提交编号必须递增。");
        id=e.id; state="loading"; value=""; waiting=true;note="提交新请求";
      } else if(e.event==="receive"){
        if(!["answer","noEvidence","error"].includes(e.result)) fail("未知响应状态。");
        if(e.id!==id||!waiting) note="忽略非当前或重复响应";
        else {state=e.result;value=state==="answer"?str(e.text,"答案"):"";waiting=false;note="接受当前响应";}
      } else fail("event 必须是 submit 或 receive。");
      return {步骤:i+1,请求:e.id,处理:note,当前状态:state};
    });
    return {轨迹:trace,最终请求:id,最终状态:state,最终回答:value};
  }

  function compare(rows) {
    list(rows,"评测题");
    if (!rows.length) fail("至少输入一条评测题。");
    function version(k) {
      let correct=0, wrongGuess=0, unanswerable=0, grounded=0, answers=0;
      for (const r of rows) {
        obj(r,"评测题");bool(r.answerable,"answerable");
        const result=obj(r[k],k);
        bool(result.correct,"correct");bool(result.grounded,"grounded");bool(result.abstained,"abstained");
        if (result.abstained&&result.grounded) fail("本实验中，拒答不能同时标为已有依据的回答。");
        if (result.correct) correct++;
        if (!result.abstained) {answers++;if(result.grounded)grounded++;}
        if (!r.answerable) {unanswerable++;if(!result.abstained)wrongGuess++;}
      }
      return {通过题数:correct,总题数:rows.length,回答中的有据比例:answers?ratio(grounded,answers):null,
          无答案题数:unanswerable,无答案时仍作答:unanswerable?ratio(wrongGuess,unanswerable):null};
    }
    return {A:version("A"),B:version("B"),说明:"null 表示没有对应样本，不能报告该比例。"};
  }

  function capstone(x) {
    const results=retrieve(x).命中, required=str(x.required,"required");
    const d=results.find(row=>row.text.includes(required));
    return d?{状态:"抽取到候选证据",出处:d.id,原句:d.text,注意:"仍需检查时效和是否真正回答问题。"}:
      {状态:"资料不足",回答:"没有找到满足证据条件的原文；不猜测。",候选编号:results.map(d=>d.id)};
  }

  const handlers=[grounding,clean,confusion,contract,retrieve,replay,compare,capstone];
  function run(index, data) {
    const i=Number(index);
    if(!Number.isInteger(i) || i<1 || i>handlers.length) fail("实验编号不存在。");
    return handlers[i-1](data);
  }
  if (typeof module !== "undefined" && module.exports) module.exports={run};
  if (typeof document==="undefined") return;
  const lab=document.querySelector("[data-lab]");
  if (!lab) return;
  const presets=JSON.parse(lab.querySelector("script").textContent);
  const input=lab.querySelector("textarea"), output=lab.querySelector("pre"), select=lab.querySelector("select");
  const show=(message)=>{output.textContent=message;};
  function reset(){
    input.value=JSON.stringify(presets[Number(select.value)][1],null,2);
    show("已加载样例。先预测，再运行。");
  }
  select.addEventListener("change",reset);
  lab.querySelector("[data-lab-reset]").addEventListener("click",reset);
  lab.querySelector("[data-lab-run]").addEventListener("click",()=>{
    try {
      if(input.value.length>20000) fail("实验只接受 20,000 字符以内的输入。");
      let data;
      try {data=JSON.parse(input.value);} catch {fail("输入不是合法 JSON。检查双引号、逗号和括号。");}
      show(JSON.stringify(run(lab.dataset.lab,data),null,2));
    } catch(error){show("未运行成功：" + error.message);}
  });
  reset();
  lab.querySelector(".ai-lab-controls").hidden=false;
})();
