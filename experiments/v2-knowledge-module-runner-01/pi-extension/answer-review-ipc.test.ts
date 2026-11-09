import { test, expect } from "bun:test";
import { mkdtempSync, writeFileSync } from "node:fs";
import { resolve, join } from "node:path";
import { invokeReviewedSearch } from "./answer-review-ipc.ts";

const root = resolve(import.meta.dir, "../../..");
const dir = mkdtempSync(join(root, ".local", "answer-review-ipc-"));
const cli = join(dir, "fixture.py");
// Explicit synthetic test data. No DB, provider, auth or network capability.
writeFileSync(cli, `import sys,json,os,time\nsys.path.insert(0,${JSON.stringify(resolve(import.meta.dir,".."))})\nfrom answer_review_ipc import stdio_policy\nfrom answer_review_adapter import build_request\nfrom test_answer_evidence_offline import row\nfrom test_answer_evidence_review_offline import proof\nimport answer_evidence_review as rv\njson.load(sys.stdin)\np=stdio_policy(*sys.argv[3:6])\nr=rv.review_disagreement('synthetic',[row()],{'x':'support'},'insufficient',None,'old',prove=proof,policy=p)\n# Split a UTF-8 Korean character across real stdout writes.\nraw=json.dumps({'review':r,'unicode':'로그인'},ensure_ascii=False).encode()\ni=raw.index('로그인'.encode())+1\nos.write(1,raw[:i]);time.sleep(.03);os.write(1,raw[i:])\n`);
const policy = { hostId: "host", provider: "synthetic-sdk", model: "reader" };
test("real private pipes deliver exact bindings/quotes and split UTF-8 output", async () => {
  const calls: Record<string,unknown>[]=[];
  const result=await invokeReviewedSearch(cli,{},root,{...policy,complete:async request=>{
    calls.push(request);
    return {ok:true,text:JSON.stringify({verdict:'support',anchor:'s0',premise:'grounded',output_quotes:[{anchor:'s0',quote:'canonical'}]}),provenance:{provider:policy.provider,model:policy.model,response_id:'SYNTHETIC-NOT-PROVIDER',input_binding:request.inputBinding,source_binding:request.sourceBinding}};
  }});
  expect(calls).toHaveLength(1);expect(result.unicode).toBe('로그인');
  expect((result.review as {reason_code:string}).reason_code).toBe('validated_review_anchor');
});
test("selected unavailable or throwing callback defers, no Jev fallback",async()=>{
  for(const complete of [undefined,async()=>{throw Error('unavailable');}]) {
    const result=await invokeReviewedSearch(cli,{},root,{...policy,complete});
    expect((result.review as {reason_code:string,source_ids:string[]}).reason_code).toBe('review_error');
    expect((result.review as {source_ids:string[]}).source_ids).toEqual([]);
  }
});
test("foreign query host cannot activate a configured callback",async()=>{
  let called=false;
  const result=await invokeReviewedSearch(cli,{host_id:'foreign'},root,{...policy,complete:async()=>{called=true;return {};}});
  expect(result.error).toBe('ReviewHostMismatch');expect(called).toBe(false);
});
