// Matched, categorical XY views of actual experimental road triangles.
import {chromium} from 'playwright';
import fs from 'node:fs';
const dir='data/chennai/experiments/ribbon-elevations/constrained';
const manifest=JSON.parse(fs.readFileSync(`${dir}/manifest.json`,'utf8'));
const browser=await chromium.launch({executablePath:'/usr/bin/chromium',headless:true,args:['--no-sandbox','--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']});
const page=await browser.newPage({viewport:{width:768,height:768}}),errors=[],rows=[];
page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
await page.route('**/world/manifest.json',r=>r.fulfill({contentType:'application/json',body:JSON.stringify(manifest)}));
await page.route('**/world/utm44-*.json',r=>r.fulfill({contentType:'application/json',body:fs.readFileSync(`${dir}/${r.request().url().split('/').pop()}`)}));
try {
 await page.goto('http://127.0.0.1:5175/world.html');await page.waitForFunction(()=>window.atlas,{}, {timeout:120000});
 for(const sector of manifest.sectors){
  await page.evaluate(id=>window.atlas.focusSector(id,true),sector.id);
  await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
  const stats=await page.evaluate(()=>window.atlas.stats());
  if(stats.errors.length||errors.length||stats.resident!==1||!stats.triangles)throw Error(JSON.stringify({sector:sector.id,stats,errors}));
  const data=await page.evaluate(()=>window.atlas.screenshot());
  fs.mkdirSync(`${dir}/comparisons/${sector.id}`,{recursive:true});
  fs.writeFileSync(`${dir}/comparisons/${sector.id}/generated.png`,Buffer.from(data.split(',')[1],'base64'));
  rows.push({id:sector.id,bounds:sector.bounds,drawCalls:stats.drawCalls,triangles:stats.triangles});
  if(rows.length%10===0)console.log('Experimental matched captures',rows.length);
 }
 fs.writeFileSync('data/chennai/validation/ribbon-map-capture.json',JSON.stringify({date:new Date().toISOString(),renderer:'Cloud Chromium SwiftShader',sectors:rows.length,errors,method:'Actual reconstructed road mesh XY flattened only in elevation for categorical comparison; stored source road polygons are bypassed.',rows},null,2));
} finally { await browser.close(); }
