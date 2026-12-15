const {test} = require('node:test');
const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
const cases = JSON.parse(execFileSync(process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3'), ['-X','utf8','-c', `import json,yaml
from pathlib import Path
print(json.dumps([{"module":p.stem,"rules":yaml.safe_load(p.read_text()).get('http',{}).get('url-rewrite',[])} for p in Path('modules/ads').glob('*.stoverride')]))`], {cwd:root}));
test('native fixed responses preserve source action semantics; no empty-response provider remains', () => {
  const unicom=cases.find(c=>c.module==='unicom');
  assert.equal(unicom.rules.length,2);
  for(const r of unicom.rules) assert.ok(r.endsWith(' - reject-img'));
  for(const c of cases) for(const r of c.rules) assert.match(r, / - reject(?:-200|-dict|-img|-array)?$/);
  const weibo=cases.find(c=>c.module==='weibo');
  assert.equal(weibo.rules.length,3);
  for(const r of weibo.rules) assert.ok(r.endsWith(' - reject-dict'));
});
test('fixed rules never depend on a response object or JS invocation', () => {
  const count = cases.reduce((n,c)=>n+c.rules.length,0);
  assert.equal(count,49);
  for(const c of cases) for(const r of c.rules) assert.doesNotMatch(r,/empty-response|\$response|\$done/);
});
test('Amap m5 splash rejection stays on the exact endpoint and preserves navigation', () => {
  const rules=cases.find(c=>c.module==='amap').rules.map(r=>r.split(' - '));
  const actions=url=>rules.filter(([pattern])=>new RegExp(pattern).test(url)).map(([,action])=>action);
  const base='m5.amap.com/ws/valueadded/alimama/splash_screen';
  for(const scheme of ['http://','https://']) {
    for(const suffix of ['','/','?scene=start','/?v=2'])
      assert.deepEqual(actions(scheme+base+suffix),['reject']);
    for(const path of [base+'_old',base+'/extra','m5.amap.com/ws/valueadded/info',
      'm5.amap.com/ws/valueadded/alimama/home','m5.amap.com/ws/map/tile','m5.amap.com/ws/search',
      base.replace('m5.', 'm5-x.'),base.replace('amap.com','amap.com.invalid'),
      'm5.amap.com/ws/navigation/route','example.invalid/?url='+base])
      assert.deepEqual(actions(scheme+path),[],path);
    assert.deepEqual(actions(scheme+'m5.amap.com/ws/shield/dsp/app/startup/init'),['reject-dict']);
  }
});
