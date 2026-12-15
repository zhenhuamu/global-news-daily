const assert = require("node:assert/strict");
const {test} = require("node:test");
const {run} = require("../web/ai-lab.js");
const lessons = require("../scripts/ai_course_depth.json");

test("all published lab presets produce useful output without network", () => {
  for (const [index,lesson] of lessons.entries()) {
    for (const [title,payload] of lesson.lab.presets) {
      let output;
      assert.doesNotThrow(() => {output = run(index+1, payload);}, `课 ${index+1}: ${title}`);
      assert.ok(output && typeof output === "object");
    }
  }
});
test("claims need both a known source and an existing literal quote", () => {
  const [,bad]=lessons[0].lab.presets[2];
  assert.match(run(1,bad)[0].核对,/找不到/);
  const [,misleading]=lessons[0].lab.presets[1];
  assert.match(run(1,misleading)[0].核对,/人工复核/);
});
test("cleanup preserves distinct queries and removes fragment-only duplicates", () => {
  const out=run(2,[
    {title:"",url:"https://example.com/a?id=1#top"},
    {title:"keep",url:"https://example.com/a?id=1#bottom"},
    {title:"repeat",url:"https://example.com/a?id=1#scroll"},
    {title:"distinct",url:"https://example.com/a?id=2"},
    {title:"untrusted",url:"https://fake@example.com/a"},
  ]);
  assert.deepEqual(out.保留.map(row=>row.title),["keep","distinct"]);
  assert.deepEqual(out.重复序号,[3]);
  assert.deepEqual(out.拒收.map(row=>row.序号),[1,5]);
});
test("high accuracy may have zero positive recall", () => {
  const out=run(3,lessons[2].lab.presets[1][1]);
  assert.deepEqual([out.准确率,out.召回率,out.F1],[.9,0,0]);
  assert.throws(()=>run(3,{actual:[1],predicted:[2]}),/只含数字/);
});
test("response contract rejects wrong types and unsupported evidence", () => {
  for (let p=0;p<3;p++) {
    assert.equal(run(4,lessons[3].lab.presets[p][1]).状态,["通过结构及逐字核对","结构不合格","证据不合格"][p]);
  }
});
test("retrieval matches keywords without inventing a result", () => {
  assert.deepEqual(run(5,lessons[4].lab.presets[0][1]).命中.map(row=>row.id),["A","B"]);
  assert.deepEqual(run(5,lessons[4].lab.presets[1][1]).命中,[]);
});
test("request replay ignores responses for older submissions", () => {
  assert.equal(run(6,lessons[5].lab.presets[0][1]).最终回答,"从北门进");
  assert.equal(run(6,lessons[5].lab.presets[1][1]).最终状态,"noEvidence");
});
test("reporting missing test coverage and insufficient evidence stays explicit", () => {
  assert.equal(run(7,lessons[6].lab.presets[1][1]).A.无答案时仍作答,null);
  assert.equal(run(8,lessons[7].lab.presets[0][1]).出处,"N1");
  assert.equal(run(8,lessons[7].lab.presets[1][1]).状态,"资料不足");
});
