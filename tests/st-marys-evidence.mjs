import {chromium} from 'playwright';
import fs from 'node:fs';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
const root='data/chennai/validation/st-marys-church';
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox','--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']});
const errors=[]; const page=await browser.newPage({viewport:{width:1000,height:800}});page.on('pageerror',e=>errors.push(e.message));
try {
 await page.goto('http://127.0.0.1:5173/tests/fixtures/st-marys-oblique.html');await page.waitForFunction(()=>window.ready);await page.screenshot({path:`${root}/oblique.png`});
 await page.setViewportSize({width:768,height:768});await page.goto('http://127.0.0.1:5175/world.html');await page.waitForFunction(()=>window.atlas,{}, {timeout:120000});
 await page.evaluate(()=>window.atlas.focusSector('utm44-211-722',true));await page.waitForFunction(()=>window.atlas.stats().pending===0);await page.waitForTimeout(100);
 const png=Buffer.from((await page.evaluate(()=>window.atlas.screenshot())).split(',')[1],'base64');
 const original=fs.readFileSync('data/chennai/validation/utm44-211-722/generated.png');
 assert.equal(hash(png),hash(original),'Source map must remain byte-identical');
 const stats=await page.evaluate(()=>window.atlas.stats());assert.deepEqual(stats.errors,[]);
 await page.setViewportSize({width:390,height:844});await page.goto('http://127.0.0.1:5175/world/st-marys-study/');
 await page.waitForFunction(()=>[...document.images].every(i=>i.complete&&i.naturalWidth>0));
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
 for(const path of ['metrics.json','reference.json','capture.json'])assert.ok((await page.request.get('http://127.0.0.1:5175/world/st-marys-study/'+path)).ok());
 assert.deepEqual(errors,[]);await page.screenshot({path:`${root}/gallery-mobile.png`,fullPage:true});
 fs.writeFileSync(`${root}/production-source-identity.json`,JSON.stringify({date:new Date().toISOString(),method:'Actual production source-map mode, original full-sector 768² north-up capture bounds. This diagnostic focus is not travel evidence. Isolated oblique fixture used only for architectural visual inspection.',sector:'utm44-211-722',baseline_png_sha256:hash(original),production_png_sha256:hash(png),identical:true,mobile_gallery_width:390,errors},null,2));
 console.log('Church source-map identity and gallery pass');
}finally {await browser.close()}
