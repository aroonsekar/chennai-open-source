import {chromium} from 'playwright';
import fs from 'node:fs';
import assert from 'node:assert/strict';
const browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox','--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']});
const context=await browser.newContext({viewport:{width:1280,height:900}}),errors=[];
context.on('page',p=>{p.on('pageerror',e=>errors.push(e.message));p.on('console',m=>{if(m.type()==='error')errors.push(m.text())})});
try{
 const page=await context.newPage();await page.goto('http://127.0.0.1:5175/world.html');await page.waitForFunction(()=>window.atlas,{}, {timeout:120000});
 assert.equal(await page.evaluate(()=>window.atlas.manifest.sectors.length),153);await page.locator('details').evaluate(e=>e.open=true);
 const next=context.waitForEvent('page');await page.getByRole('link',{name:'Southern road-network audit ↗'}).click();const gallery=await next;await gallery.waitForLoadState();
 assert.equal(await gallery.evaluate(()=>document.characterSet),'UTF-8');assert.equal(await gallery.locator('article').count(),6);
 assert.match(await gallery.locator('body').innerText(),/51 full-source components; 75 components inside rendered coverage/);
 const images=await gallery.locator('img').evaluateAll(async images=>Promise.all(images.map(async i=>{i.loading='eager';await i.decode();return [i.naturalWidth,i.naturalHeight]})));
 assert.equal(images.length,12);assert.ok(images.every(([w,h])=>w===768&&h===768));
 const refs=await gallery.getByRole('link',{name:'Reference metadata',exact:true}).evaluateAll(a=>a.map(e=>e.href));
 for(const href of refs){const r=await (await gallery.request.get(href)).json();assert.equal(r.map_crs,'EPSG:32644');assert.equal(r.north_up,true);assert.equal(r.map_pixels,768);assert.equal(r.map_bounds[2]-r.map_bounds[0],r.map_bounds[3]-r.map_bounds[1]);assert.ok(Math.abs(r.map_metres_per_pixel*768-(r.map_bounds[2]-r.map_bounds[0]))<.001);}
 const summary=await (await gallery.request.get(new URL('summary.json',gallery.url()).href)).json();assert.equal(summary.new_component_findings.drive_class_boundary_paths,5);assert.equal(summary.new_component_findings.excluded_class_paths,1);assert.equal(summary.new_component_findings.unexpected_in_scope_drive_ways,0);
 await gallery.screenshot({path:'data/chennai/validation/runtime-road-graph/browser-desktop.png'});await gallery.setViewportSize({width:390,height:844});assert.ok(await gallery.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));await gallery.screenshot({path:'data/chennai/validation/runtime-road-graph/browser-mobile.png'});
 await gallery.getByRole('link',{name:'Explorer',exact:true}).click();await gallery.waitForFunction(()=>window.atlas,{}, {timeout:120000});assert.equal(await gallery.evaluate(()=>window.atlas.manifest.sectors.length),153);assert.deepEqual(errors,[]);
 fs.writeFileSync('data/chennai/validation/runtime-road-graph/browser.json',JSON.stringify({date:new Date().toISOString(),browser:'Chromium headless with SwiftShader for explorer entry/return',desktop:[1280,900],mobile_viewport:[390,844],images_decoded:12,matched_metadata_files:6,source_components:51,clipped_components:75,runtime_sectors:153,errors,scope:'Matched vector diagnostic gallery and real explorer links. No new 3D geographic rendering claim or hardware performance measurement.'},null,2));console.log('ROAD NETWORK GALLERY PASS');
}finally{await browser.close();}
