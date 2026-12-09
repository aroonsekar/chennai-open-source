import { chromium } from 'playwright';
import assert from 'node:assert/strict';
import fs from 'node:fs';
const root='data/chennai/references/south-01-buildings/audit';
const browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox','--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']});
const context=await browser.newContext({viewport:{width:1280,height:900}}),errors=[];
context.on('page',page=>{page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});});
try {
 const page=await context.newPage();await page.goto('http://127.0.0.1:5175/world.html');
 await page.waitForFunction(()=>window.atlas,{}, {timeout:120000});
 assert.equal(await page.evaluate(()=>window.atlas.manifest.sectors.length),153);
 await page.locator('details').evaluate(e=>e.open=true);
 const next=context.waitForEvent('page');await page.getByRole('link',{name:'Southern footprint provenance audit ↗'}).click();
 const gallery=await next;await gallery.waitForLoadState();
 assert.equal(await gallery.evaluate(()=>document.characterSet),'UTF-8');
 assert.match(await gallery.locator('body').innerText(),/None has been merged into accepted OSM/);
 assert.equal(await gallery.locator('article').count(),45);
 const images=await gallery.locator('img').evaluateAll(async images=>Promise.all(images.map(async image=>{image.loading='eager';await image.decode();return [image.naturalWidth,image.naturalHeight]})));
 assert.equal(images.length,90);assert.ok(images.every(([w,h])=>w===768&&h===768));
 const metrics=await (await gallery.request.get(new URL('metrics.json',gallery.url()).href)).json();
 assert.equal(metrics.reference_features,39923);assert.equal(metrics.screened_candidates,4520);
 const refs=await gallery.locator('article a').evaluateAll(links=>links.filter(a=>a.href.endsWith('reference.json')).map(a=>a.href));
 for(const href of refs){const r=await (await gallery.request.get(href)).json();assert.equal(r.crs,'EPSG:32644');assert.equal(r.north_up,true);assert.equal(r.pixels,768);assert.equal(r.bounds[2]-r.bounds[0],2000);assert.equal(r.bounds[3]-r.bounds[1],2000);}
 await gallery.screenshot({path:`${root}/browser-desktop.png`});
 await gallery.setViewportSize({width:390,height:844});
 assert.ok(await gallery.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 await gallery.screenshot({path:`${root}/browser-mobile.png`});
 await gallery.getByRole('link',{name:'Explorer',exact:true}).click();await gallery.waitForFunction(()=>window.atlas,{}, {timeout:120000});
 assert.equal(await gallery.evaluate(()=>window.atlas.manifest.sectors.length),153);assert.deepEqual(errors,[]);
 fs.writeFileSync(`${root}/browser.json`,JSON.stringify({date:new Date().toISOString(),browser:'Chromium ANGLE SwiftShader',images:90,matched_metadata:45,desktop:[1280,900],mobile_viewport:[390,844],runtime_sectors:153,errors,scope:'Source-provenance gallery, not new 3D geometry validation. All linked images and matched-bound metadata checked.'},null,2));
 console.log('FOOTPRINT AUDIT GALLERY PASS: 90 images,45 matched metadata files,desktop/mobile,source world unchanged');
}finally{await browser.close();}
