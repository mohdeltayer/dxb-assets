'use strict';
const assert=require('node:assert/strict');
const {spawnSync}=require('node:child_process');
const {validate}=require('./validate-cover.cjs');
const source=require('./arabic-reel-cover-layouts.json');
let count=0;
function test(label,change,code,geometryOnly=false) {
  const data=structuredClone(source);
  change(data);
  const result=validate(data,{geometryOnly});
  assert.equal(result.ok,!code,label);
  if(code)assert(result.errors.some(e=>e.code===code),label+JSON.stringify(result));
  count++;
}
test('reference',()=>{});
test('null',d=>d.brand=null,'TYPE');
test('missing',d=>delete d.layouts.scene,'MISSING');
test('extra',d=>d.layouts.other={},'UNKNOWN');
test('wrong size',d=>d.canvas[0]=720,'LOCKED');
test('grid moved',d=>d.grid[1]++,'LOCKED');
test('tampered overlay',d=>d.keepClear.topRight[0]++,'LOCKED',true);
test('fraction',d=>d.brand.logoContain[0]=1.5,'TYPE');
test('negative width',d=>d.headline.box[2]=-1,'SIZE');
test('out of canvas',d=>d.brand.logoContain[0]=-1,'CANVAS');
test('crop',d=>d.brand.logoContain[1]=239,'GRID');
test('safe drift',d=>d.brand.logoContain[0]++,'LOCKED');
test('allowed draft',d=>d.brand.logoContain[0]++,null,true);
test('touch permitted',d=>d.layouts.solo.faceContain[0][3]=304,null,true);
test('one pixel intrusion',d=>d.layouts.solo.faceContain[0][3]=305,'OVERLAP',true);
test('logo hits badge',d=>d.brand.logoContain[0]=740,'OVERLAP');
test('line fit',d=>d.headline.lineBoxes[0][0]--,'LINE_FIT');
test('line collision',d=>d.headline.lineBoxes[1][1]=1243,'LINE_ORDER');
test('anchor',d=>d.headline.inkRightX--,'ALIGN');
test('eyes outside',d=>d.layouts.solo.eyeTargets[0][1]=856,'EYE');
test('duo order',d=>d.layouts.duo.faceContain.reverse(),'DUO_ORDER');
test('duo eyes',d=>d.layouts.duo.eyeTargets[1][1]+=101,'EYE_LEVEL');
test('scene target',d=>d.layouts.scene.detailCenter[0]++,'CENTER');
test('bad shape',d=>d.layouts.duo.faceContain.pop(),'SHAPE');
test('shade',d=>d.shade.rect[2]=400,'SHADE');
test('gradient range',d=>d.shade.stopsYOpacity[0][1]=1.2,'OPACITY');
test('gradient order',d=>d.shade.stopsYOpacity[1][0]=944,'STOP');
for(const [input,status] of [[JSON.stringify(source),0],['null',1],['{',2]]) {
  const proc=spawnSync(process.execPath,[require.resolve('./validate-cover.cjs'),'-','--json'],{input,encoding:'utf8'});
  assert.equal(proc.status,status);
  assert.equal(JSON.parse(proc.stdout).exitCode,status);
  count++;
}
console.log(count+' tests passed');
