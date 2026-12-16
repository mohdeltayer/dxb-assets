#!/usr/bin/env node
// Node 18+, no dependencies. Fixed reference embedded separately from the file under test.
'use strict';
const fs = require('node:fs');
const {isDeepStrictEqual: equal} = require('node:util');
const reference = {
  "version": "1.0",
  "units": "px",
  "origin": "top-left",
  "rect": "[x,y,width,height], right and bottom exclusive",
  "canvas": [1080,1920],
  "grid": [0,240,1080,1440],
  "keepClear": {
    "topRight": [840,240,240,240],
    "bottomLeft": [0,1450,440,290],
    "mobileWebCenter": [440,860,200,200]
  },
  "brand": {
    "logoContain": [64,480,112,64],
    "category": [736,480,280,64],
    "categoryFontPx": 40,
    "categoryCenter": [876,512]
  },
  "shade": {
    "color": "#000000",
    "rect": [0,944,1080,736],
    "stopsYOpacity": [
      [944,0],
      [1080,0.78],
      [1420,0.92],
      [1680,0.92]
    ]
  },
  "headline": {
    "font": "Noto Sans Arabic",
    "weight": 900,
    "color": "#FFFFFF",
    "targetWordsTotal": [3,6],
    "direction": "rtl",
    "language": "ar",
    "align": "right",
    "box": [64,1080,952,340],
    "lineBoxes": [
      [64,1080,952,164],
      [64,1256,952,164]
    ],
    "inkRightX": 1016,
    "inkCenterY": [1162,1338],
    "fontPxTry": [112,108,104,100,96],
    "sameSizeBothLines": true
  },
  "layouts": {
    "solo": {
      "faceContain": [
        [240,556,600,300]
      ],
      "eyeTargets": [
        [540,708]
      ]
    },
    "duo": {
      "faceContain": [
        [664,556,352,476],
        [64,556,352,476]
      ],
      "eyeTargets": [
        [840,708],
        [240,708]
      ],
      "order": "right then left"
    },
    "scene": {
      "detailContain": [184,564,712,280],
      "detailCenter": [540,704]
    }
  }
};

function validate(doc, {geometryOnly = false} = {}) {
  const errors = [];
  const fail = (code,path,message) => errors.push({code,path,message});
  const object = x => x !== null && typeof x === 'object' && !Array.isArray(x);
  const int = Number.isSafeInteger;
  // Walk only the fields this validator owns. Extra editorial data is allowed.
  function schema(expected, actual, path) {
    if (object(expected)) {
      if (!object(actual)) return fail('TYPE',path,'Expected an object');
      for (const [k,v] of Object.entries(expected)) {
        const p = path ? path+'.'+k : k;
        if (!Object.hasOwn(actual,k)) fail('MISSING',p,'Required field missing');
        else schema(v,actual[k],p);
      }
      if (path==='layouts' || path==='keepClear') {
        for (const k of Object.keys(actual)) if (!Object.hasOwn(expected,k))
          fail('UNKNOWN',path+'.'+k,'Unsupported in v1.0');
      }
    } else if (Array.isArray(expected)) {
      if (!Array.isArray(actual) || actual.length!==expected.length)
        return fail('SHAPE',path,'Expected array of length '+expected.length);
      expected.forEach((v,i)=>schema(v,actual[i],path+'['+i+']'));
    } else if (typeof expected !== typeof actual ||
        (typeof expected==='number' && !(path.startsWith('shade.stopsYOpacity') && path.endsWith('[1]') ?
          Number.isFinite(actual) : int(actual)))) {
      fail('TYPE',path,typeof expected==='number'?'Expected finite numeric value (integer for pixels)': 'Expected '+typeof expected);
    }
  }
  schema(reference,doc,'');
  if (errors.length) return {ok:false,errors};
  const lock=(p,a,b)=>{if(!equal(a,b))fail('LOCKED',p,'Expected '+JSON.stringify(b)+'; got '+JSON.stringify(a));};
  for (const k of ['version','units','origin','rect','canvas','grid']) lock(k,doc[k],reference[k]);
  for (const k of Object.keys(reference.keepClear)) lock('keepClear.'+k,doc.keepClear[k],reference.keepClear[k]);
  for (const k of ['font','weight','color','targetWordsTotal','direction','language','align','sameSizeBothLines','fontPxTry']) lock('headline.'+k,doc.headline[k],reference.headline[k]);
  lock('shade.color',doc.shade.color,reference.shade.color);
  lock('brand.categoryFontPx',doc.brand.categoryFontPx,40);
  lock('layouts.duo.order',doc.layouts.duo.order,'right then left');

  const grid=reference.grid, canvas=[0,0,...reference.canvas];
  const endX=r=>r[0]+r[2], endY=r=>r[1]+r[3];
  const inside=(a,b)=>a[0]>=b[0] && a[1]>=b[1] && endX(a)<=endX(b) && endY(a)<=endY(b);
  function separate(p,a,q,b) {
    const w=Math.min(endX(a),endX(b))-Math.max(a[0],b[0]);
    const h=Math.min(endY(a),endY(b))-Math.max(a[1],b[1]);
    if(w>0 && h>0) fail('OVERLAP',p,'Intersects '+q+' by '+w+' x '+h+' px');
  }
  function box(p,r,base,critical=true) {
    if(!geometryOnly && base) lock(p,r,base);
    if(r[2]<=0||r[3]<=0) fail('SIZE',p,'Width and height must be positive');
    if(!inside(r,canvas)) fail('CANVAS',p,'Outside 1080 x 1920 canvas');
    if(!inside(r,grid)) fail('GRID',p,'Outside profile grid: x=[0,1080), y=[240,1680)');
    if(critical) for(const [k,b] of Object.entries(reference.keepClear)) separate(p,r,'keepClear.'+k,b);
  }
  function center(p,pt,r) {
    if(pt[0]!==r[0]+r[2]/2 || pt[1]!==r[1]+r[3]/2) fail('CENTER',p,'Must match rectangle midpoint');
  }
  const {brand:b,headline:h,shade:s,layouts:l}=doc;
  const shared=[['brand.logoContain',b.logoContain,reference.brand.logoContain],
    ['brand.category',b.category,reference.brand.category],['headline.box',h.box,reference.headline.box]];
  shared.forEach(([p,r,base],i)=>{
    box(p,r,base);
    for(const [q,t] of shared.slice(0,i)) separate(p,r,q,t);
  });
  center('brand.categoryCenter',b.categoryCenter,b.category);
  h.lineBoxes.forEach((r,i)=>{
    const p='headline.lineBoxes['+i+']';
    box(p,r,reference.headline.lineBoxes[i]);
    if(!inside(r,h.box)) fail('LINE_FIT',p,'Outside headline.box');
    // Right edge is an exclusive alignment boundary, not an occupied pixel.
    if(endX(r)!==h.inkRightX) fail('ALIGN','headline.inkRightX','Must equal right boundary of '+p);
    if(h.inkCenterY[i]!==r[1]+r[3]/2) fail('CENTER','headline.inkCenterY['+i+']','Must match line midpoint');
  });
  if(endY(h.lineBoxes[0])>h.lineBoxes[1][1]) fail('LINE_ORDER','headline.lineBoxes','Lines overlap or are reversed');
  box('shade.rect',s.rect,reference.shade.rect,false);
  if(!inside(h.box,s.rect)) fail('SHADE','shade.rect','Must cover headline.box');
  if(!geometryOnly) lock('shade.stopsYOpacity',s.stopsYOpacity,reference.shade.stopsYOpacity);
  s.stopsYOpacity.forEach(([y,a],i,stops)=>{
    const p='shade.stopsYOpacity['+i+']';
    if(a<0||a>1) fail('OPACITY',p,'Opacity outside [0,1]');
    if((i===0 && y!==s.rect[1]) || (i===stops.length-1 && y!==endY(s.rect)) ||
       (i>0 && y<=stops[i-1][0])) fail('STOP',p,'Stops must increase from shade top to bottom');
  });
  function subject(p,r,base) {
    box(p,r,base);
    for(const [q,t] of shared) separate(p,r,q,t);
  }
  for(const k of ['solo','duo']) {
    const layout=l[k],base=reference.layouts[k],prefix='layouts.'+k;
    layout.faceContain.forEach((r,i)=>{
      subject(prefix+'.faceContain['+i+']',r,base.faceContain[i]);
      const p=prefix+'.eyeTargets['+i+']',pt=layout.eyeTargets[i];
      if(!geometryOnly) lock(p,pt,base.eyeTargets[i]);
      if(!inside([...pt,1,1],r)) fail('EYE',p,'Eye target outside its face box');
    });
  }
  const [right,left]=l.duo.faceContain;
  if(endX(left)>right[0]) fail('DUO_ORDER','layouts.duo.faceContain','Expected separate right then left zones');
  if(Math.abs(l.duo.eyeTargets[0][1]-l.duo.eyeTargets[1][1])>100)
    fail('EYE_LEVEL','layouts.duo.eyeTargets','Vertical difference exceeds 100 px');
  subject('layouts.scene.detailContain',l.scene.detailContain,reference.layouts.scene.detailContain);
  center('layouts.scene.detailCenter',l.scene.detailCenter,l.scene.detailContain);
  return {ok:errors.length===0,errors};
}
module.exports={validate};
if(require.main===module) {
  const args=process.argv.slice(2), files=args.filter(a=>!a.startsWith('--'));
  const json=args.includes('--json'), geometryOnly=args.includes('--geometry-only');
  const usage='Usage: node validate-cover.cjs <layout.json | -> [--json] [--geometry-only]';
  function report(result,status) {
    process.exitCode=status;
    if(json) console.log(JSON.stringify({...result,exitCode:status,mode:geometryOnly?'geometry-only':'locked'}));
    else if(result.ok) console.log('PASS: solo, duo, scene ('+(geometryOnly?'geometry-only':'locked v1.0')+')');
    else for(const e of result.errors) console.error(e.code+' '+e.path+': '+e.message);
  }
  if(args.includes('--help')) console.log(usage);
  else if(files.length!==1 || args.some(a=>a.startsWith('--')&&!['--json','--geometry-only'].includes(a)))
    report({ok:false,errors:[{code:'USAGE',path:'cli',message:usage}]},2);
  else {
    let doc;
    try { doc=JSON.parse(fs.readFileSync(files[0]==='-'?0:files[0],'utf8').replace(/^\uFEFF/,'')); }
    catch(e) {report({ok:false,errors:[{code:'INPUT',path:files[0],message:e.message}]},2);}
    if(doc!==undefined) {const r=validate(doc,{geometryOnly});report(r,r.ok?0:1);}
  }
}
