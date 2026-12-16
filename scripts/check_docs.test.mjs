import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {checkMarkdown,checkWorkflow} from './check_docs.mjs';

function fixture(t,files) {
  const root=fs.mkdtempSync(path.join(os.tmpdir(),'stateabi-doc-check-'));
  for (const [name,body] of Object.entries(files)) fs.writeFileSync(path.join(root,name),body);
  t.after(()=>{
    const resolved=fs.realpathSync(root);
    assert.equal(path.dirname(resolved),fs.realpathSync(os.tmpdir()));
    assert.ok(path.basename(resolved).startsWith('stateabi-doc-check-'));
    fs.rmSync(resolved,{recursive:true,force:true});
  });
  return root;
}

test('checks reference links and duplicated heading anchors',t=>{
  const root=fixture(t,{'README.md':'# Start\n\n[Read][guide]\n\n[guide]: guide.md#hello-world-1\n',
    'guide.md':'# Hello world\n\n## Hello world\n'});
  assert.deepEqual(checkMarkdown(root,['README.md']).errors,[]);
});
test('reports missing files and headings',t=>{
  const root=fixture(t,{'README.md':'# Start\n\n[Missing](absent.md) [Heading](#absent)\n'});
  assert.equal(checkMarkdown(root,['README.md']).errors.length,2);
});
test('ignores examples in fenced code and does not fetch external URLs',t=>{
  const root=fixture(t,{'README.md':'# Start\n\n```text\n[Example](missing.md)\n```\n\n[Web](https://example.invalid/)\n'});
  assert.deepEqual(checkMarkdown(root,['README.md']),{checked:0,errors:[]});
});
test('rejects traversal and local file URLs',t=>{
  const root=fixture(t,{'README.md':'# Start\n\n[Outside](../other.md) [Local](file:///private.txt)\n'});
  assert.equal(checkMarkdown(root,['README.md']).errors.length,2);
});
test('detects path case differences on Windows too',t=>{
  const root=fixture(t,{'README.md':'# Start\n\n[Guide](Guide.md)\n','guide.md':'# Guide\n'});
  assert.equal(checkMarkdown(root,['README.md']).errors.length,1);
});
test('requires immutable actions and no stored checkout token',()=>{
  const workflow={name:'Check',on:['pull_request'],permissions:{contents:'read'},jobs:{check:{'timeout-minutes':5,
    steps:[{uses:'actions/checkout@'+'a'.repeat(40),with:{'persist-credentials':false}}]}}};
  assert.deepEqual(checkWorkflow(workflow),[]);
  workflow.jobs.check.steps[0].uses='actions/checkout@v6';
  delete workflow.jobs.check.steps[0].with;
  assert.equal(checkWorkflow(workflow).length,2);
});
