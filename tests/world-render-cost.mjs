// Diagnostic context-attribute experiment only; production source is unchanged.
// Matched cameras, viewport and quality. Sequential browser runs avoid GPU contention.
import { chromium } from 'playwright';
import fs from 'node:fs';
import assert from 'node:assert/strict';
const fxaaExperiment=process.env.WORLD_RENDER_FXAA==='1';
const indexExperiment=process.env.WORLD_RENDER_INDEX==='1';
const out=indexExperiment?'data/chennai/validation/render-cost-01/exact-index':fxaaExperiment?'data/chennai/validation/render-cost-01/fxaa':'data/chennai/validation/render-cost-01';fs.mkdirSync(out,{recursive:true});
const browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox','--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']});
const variants=indexExperiment?[{id:'baseline',preserveDrawingBuffer:true,antialias:true,query:'?geometry=expanded'},{id:'exact-index',preserveDrawingBuffer:true,antialias:true,query:'?geometry=exact-index'}]:fxaaExperiment?[{id:'baseline',preserveDrawingBuffer:true,antialias:true,query:'?geometry=expanded'},{id:'fxaa',preserveDrawingBuffer:true,antialias:false,query:'?presentation=fxaa'}]:[{id:'baseline',preserveDrawingBuffer:true,antialias:true,query:'?geometry=expanded'},{id:'no-preserve',preserveDrawingBuffer:false,antialias:true,query:'?geometry=expanded'},{id:'no-msaa',preserveDrawingBuffer:false,antialias:false,query:'?geometry=expanded'}];
const places=[{id:'central',ll:[80.275,13.074]},{id:'mylapore',ll:[80.27,13.034]}],rows=[];
try {
 for(let repetition=0;repetition<2;repetition++)for(const place of places)for(const variant of repetition?variants.toReversed():variants){
  const context=await browser.newContext({viewport:{width:1280,height:900},deviceScaleFactor:1});
  await context.addInitScript(({preserveDrawingBuffer,antialias})=>{
   const original=HTMLCanvasElement.prototype.getContext;
   HTMLCanvasElement.prototype.getContext=function(kind,attributes){
    if(kind==='webgl'||kind==='webgl2'){
     const gl=original.call(this,kind,{...attributes,preserveDrawingBuffer,antialias});
     if(gl){const ext=gl.getExtension('WEBGL_debug_renderer_info');window.contextExperiment={attributes:gl.getContextAttributes(),samples:gl.getParameter(gl.SAMPLES),renderer:ext?gl.getParameter(ext.UNMASKED_RENDERER_WEBGL):gl.getParameter(gl.RENDERER)};}
     return gl;
    }
    return original.call(this,kind,attributes);
   };
  },variant);
  const page=await context.newPage(),errors=[];
  page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
  const cdp=await context.newCDPSession(page);await cdp.send('Performance.enable');
  await page.goto(`http://127.0.0.1:5175/world.html${variant.query ?? ''}`);await page.waitForFunction(()=>window.atlas,{}, {timeout:120000});
  if(variant.id==='fxaa')assert.equal((await page.evaluate(()=>window.atlas.stats())).presentation?.mode,'experimental FXAA','Restore the archived rejected FXAA experiment before testing it');
  if(variant.id==='exact-index')assert.match((await page.evaluate(()=>window.atlas.stats())).geometryIndexing,/exact Float32/);
  await page.evaluate(ll=>window.atlas.visit(...ll),place.ll);await page.waitForFunction(()=>window.atlas.stats().pending===0);
  await page.evaluate(()=>new Promise(resolve=>{let frames=0;function tick(){if(++frames>=24)resolve();else requestAnimationFrame(tick);}requestAnimationFrame(tick);}));
  const before=Object.fromEntries((await cdp.send('Performance.getMetrics')).metrics.map(m=>[m.name,m.value]));
  const sample=await page.evaluate(()=>new Promise(resolve=>{
   const times=[],start=window.atlas.stats();let last=performance.now();
   function tick(now){times.push(now-last);last=now;if(times.length<61)requestAnimationFrame(tick);else resolve({start,end:window.atlas.stats(),times:times.slice(1),context:window.contextExperiment});}
   requestAnimationFrame(tick);
  }));
  const after=Object.fromEntries((await cdp.send('Performance.getMetrics')).metrics.map(m=>[m.name,m.value]));
  assert.deepEqual(errors,[]);assert.deepEqual(sample.end.errors,[]);assert.equal(sample.start.triangles,sample.end.triangles);assert.equal(sample.end.resident,4);
  const sorted=[...sample.times].sort((a,b)=>a-b),seconds=after.Timestamp-before.Timestamp;
  const row={repetition,place:place.id,variant:variant.id,viewCoordinate:sample.end.viewCoordinate,cameraPosition:sample.end.cameraPosition,origin:sample.end.originUTM,sectorIds:sample.end.sectorIds,context:sample.context,frames:sample.times.length,meanMs:sample.times.reduce((a,b)=>a+b,0)/sample.times.length,medianMs:sorted[Math.floor(sorted.length*.5)],p95Ms:sorted[Math.floor(sorted.length*.95)],drawCalls:sample.end.drawCalls,triangles:sample.end.triangles,worldTriangles:sample.end.triangles-(sample.end.presentation?.postprocessDraws ?? 0),applicationFrames:sample.end.frames-sample.start.frames,resident:sample.end.resident,taskMsPerObservedFrame:1000*(after.TaskDuration-before.TaskDuration)/(sample.end.frames-sample.start.frames),scriptMsPerObservedFrame:1000*(after.ScriptDuration-before.ScriptDuration)/(sample.end.frames-sample.start.frames),mainThreadTaskShare:(after.TaskDuration-before.TaskDuration)/seconds,intervals:sample.times,errors};
  rows.push(row);fs.writeFileSync(`${out}/samples.json`,JSON.stringify({status:'diagnostic experiment; no production settings changed',method:'Sequential 1280x900 Low-quality stationary views, 24 warm-up frames and 60 measured RAF intervals per run; two repetitions with reversed variant order. CDP TaskDuration includes browser/main-thread work but not a complete GPU timing. ANGLE SwiftShader software renderer; no hardware claim.',rows},null,2));
  if(repetition===0)await page.screenshot({path:`${out}/${place.id}-${variant.id}.png`});
  console.log(JSON.stringify({...row,intervals:undefined,context:undefined}));await context.close();
 }
 for(const place of places){const subset=rows.filter(r=>r.place===place.id);assert.equal(new Set(subset.map(r=>JSON.stringify([r.cameraPosition,r.viewCoordinate,r.origin,[...r.sectorIds].sort(),r.worldTriangles ?? r.triangles]))).size,1,'Views or geometry differ');}
 console.log('MATCHED CONTEXT BENCHMARK COMPLETE',rows.length);
} finally {await browser.close();}
