// Standalone installed-SDK loader/execute probe. Never starts a real child or session.
import assert from 'node:assert/strict';
import { createRequire, syncBuiltinESMExports } from 'node:module';
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { resolve, dirname } from 'node:path';
const require = createRequire(import.meta.url);
const cp = require('node:child_process');
const net = require('node:net');
const http = require('node:http');
const https = require('node:https');
const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, '../../..');
const out = resolve(root, '.local/g16-subject-inspection-p2a');
const cases = JSON.parse(readFileSync(resolve(out, 'adapter-parity-cases.json'), 'utf8'));
const calls = [], blocked = [];
const deny = () => { blocked.push('forbidden transport/process'); throw Error('offline guard'); };
// Guards BEFORE installed SDK or application imports. execFile is only a fake JSON port.
for (const name of ['spawn','spawnSync','exec','execSync','execFileSync','fork']) cp[name] = deny;
net.Socket.prototype.connect = deny;
http.request = http.get = https.request = https.get = deny;
globalThis.fetch = deny;
cp.execFile = (exe, args, opts, callback) => {
  assert.equal(exe, '/usr/bin/python3');
  assert.deepEqual(args, [resolve(here, '../knowledge_cli.py'), 'subject']);
  assert.equal(opts.cwd, root);
  assert.equal(opts.timeout, 15000);
  return { stdin: { end(text) {
    const input = JSON.parse(text);
    calls.push(input);
    const found = cases.find(c => JSON.stringify(c.input) === JSON.stringify(input));
    assert.ok(found, 'no unapproved fake backend request');
    queueMicrotask(() => callback(null, JSON.stringify(found.output)));
  } } };
};
syncBuiltinESMExports();
const sdk = '/home/lazydino/.npm-global/lib/node_modules/@earendil-works/pi-coding-agent';
const started = performance.now();
const { loadExtensions } = await import(`${sdk}/dist/core/extensions/loader.js`);
const { validateToolArguments } = await import(`${sdk}/node_modules/@earendil-works/pi-ai/dist/utils/validation.js`);
let count = 0;
const check = async (name, fn) => { await fn(); count++; console.log('PASS '+name); };
let tool;
await check('installed SDK registers actual knowledge_subject once, no subprocess at load', async () => {
  const loaded = await loadExtensions([resolve(here,'knowledge.ts')], root);
  assert.deepEqual(loaded.errors, []);
  assert.equal(loaded.extensions.length, 1);
  const ext = loaded.extensions[0];
  tool = ext.tools.get('knowledge_subject')?.definition;
  assert.ok(tool);
  assert.ok(ext.tools.has('knowledge_record'));
  assert.equal(calls.length, 0);
});
await check('actual public schema/annotations rejects mutation and authority fields', () => {
  assert.equal(tool.parameters.additionalProperties, false);
  assert.deepEqual(tool.parameters.required, ['action']);
  assert.deepEqual(Object.keys(tool.parameters.properties).sort(), ['action','cursor','domain','limit','name','subject_id']);
  assert.equal(tool.annotations.readOnlyHint, true);
  assert.equal(tool.annotations.destructiveHint, false);
  assert.ok(tool.outputSchema);
  for (const input of [{action:'create'}, {action:'merge'}, {action:'list',host_id:'foreign'}, {action:'list',dsn:'fake'}, {action:'list',limit:101}, {action:'inspect',subject_id:'invalid'}]) {
    assert.throws(() => validateToolArguments(tool, {type:'toolCall',id:'probe',name:tool.name,arguments:input}));
  }
});
await check('schema-valid success tool/CLI parity, complete JSON and caller immutability', async () => {
  for (const c of cases.filter(c => c.output.ok)) {
    const original = JSON.stringify(c.input);
    const valid = validateToolArguments(tool, {type:'toolCall',id:'probe',name:tool.name,arguments:c.input});
    const result = await tool.execute('probe',valid,undefined,undefined,{cwd:root});
    assert.deepEqual(JSON.parse(result.content[0].text),c.output);
    assert.deepEqual(result.details,c.output);
    assert.deepEqual(result.structuredContent,c.output);
    assert.equal(result.isError,false);
    assert.equal(JSON.stringify(c.input),original);
  }
});
await check('bypassed-schema forged/mutating/invalid inputs reach same fail-closed CLI response', async () => {
  for (const c of cases.filter(c => !c.output.ok)) {
    const before=JSON.stringify(c.input);
    const result=await tool.execute('probe',c.input,undefined,undefined,{cwd:root});
    assert.equal(result.isError,true);
    assert.deepEqual(result.structuredContent,c.output);
    assert.deepEqual(JSON.parse(result.content[0].text),c.output);
    assert.equal(JSON.stringify(c.input),before);
  }
});
assert.deepEqual(blocked,[]);
const receipt={ok:true,checks:count,adapter_cases:calls.length,blocked_attempts:blocked,
  elapsed_seconds:Number(((performance.now()-started)/1000).toFixed(4)),
  actual_installed_sdk_loader:true,real_subprocesses:0,real_db:false,model_calls:0,
  live_session_reload:false,tool:'knowledge_subject',command:'subject'};
writeFileSync(resolve(out,'registration-result.json'),JSON.stringify(receipt,null,2)+'\n');
console.log(JSON.stringify(receipt));
