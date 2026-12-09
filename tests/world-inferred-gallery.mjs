import {chromium} from 'playwright';
import fs from 'node:fs';
import assert from 'node:assert/strict';
const browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox']});
const page=await browser.newPage({viewport:{width:1280,height:900}}),errors=[];
page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
try{
 await page.goto('http://127.0.0.1:5175/world/inferred/south-01/');
 assert.match(await page.locator('body').innerText(),/unverified machine detections/);
 const images=await page.locator('img').evaluateAll(async images=>Promise.all(images.map(async i=>{await i.decode();return [i.naturalWidth,i.naturalHeight]})));
 assert.deepEqual(images,[[1280,900],[1280,900],[768,768]]);
 const r=await (await page.request.get('http://127.0.0.1:5175/world/inferred/south-01/summary.json')).json();assert.equal(r.candidates,4247);assert.equal(r.flat_capture_rgb_identical,true);
 await page.screenshot({path:'data/chennai/validation/inferred-south-01/gallery-desktop.png'});
 await page.setViewportSize({width:390,height:844});assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));await page.screenshot({path:'data/chennai/validation/inferred-south-01/gallery-mobile.png'});
 await page.getByRole('link',{name:'Source provenance',exact:true}).click();assert.match(await page.locator('body').innerText(),/None has been merged into accepted OSM/);await page.getByRole('link',{name:'separately labelled opt-in pilot',exact:true}).click();assert.match(await page.locator('h1').innerText(),/inferred footprint pilot/);assert.deepEqual(errors,[]);
 fs.writeFileSync('data/chennai/validation/inferred-south-01/gallery-browser.json',JSON.stringify({images,desktop:[1280,900],mobile_viewport:[390,844],roundtrip_to_provenance:true,errors},null,2));console.log('INFERRED GALLERY PASS');
}finally{await browser.close();}
