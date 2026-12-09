import {chromium} from 'playwright';
import fs from 'node:fs';
import assert from 'node:assert/strict';
const data='data/chennai/experiments/south-04/ribbon-elevations/terrain-pilot',out='data/chennai/experiments/south-04/validation-detail/sea-crop';
const ref=JSON.parse(fs.readFileSync(`${out}/reference.json`));
const browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox','--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']});
const page=await browser.newPage({viewport:{width:1024,height:1024}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
try{
 await page.route('**/world/manifest.json',r=>r.fulfill({path:`${data}/manifest.json`,contentType:'application/json'}));
 await page.route(/\/world\/utm44-[\d-]+\.json(?:\.gz)?$/,r=>{const name=new URL(r.request().url()).pathname.split('/').at(-1);return r.fulfill({path:`${data}/${name}`,contentType:name.endsWith('.gz')?'application/octet-stream':'application/json'})});
 await page.goto('http://127.0.0.1:5175/world.html');await page.waitForFunction(()=>window.atlas,{}, {timeout:120000});await page.evaluate(b=>window.atlas.focusBounds(b),ref.bounds);
 const stats=await page.evaluate(()=>window.atlas.stats());assert.deepEqual(stats.errors,[]);assert.deepEqual(errors,[]);
 const dataUrl=await page.evaluate(()=>window.atlas.screenshot());fs.writeFileSync(`${out}/generated.png`,Buffer.from(dataUrl.split(',')[1],'base64'));fs.writeFileSync(`${out}/capture.json`,JSON.stringify({...ref,method:'Actual production WebGL source-map mode with isolated candidate HTTP substitution; no geometry override.',renderer:'Cloud Chromium ANGLE SwiftShader',stats,errors},null,2));
}finally{await browser.close()}
