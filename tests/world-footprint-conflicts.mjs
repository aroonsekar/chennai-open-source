import { chromium } from 'playwright';
import fs from 'node:fs';
import assert from 'node:assert/strict';
import crypto from 'node:crypto';
const root='public/world/footprint-conflicts/south-01';
const review=JSON.parse(fs.readFileSync(`${root}/review.json`));
const digest=()=>crypto.createHash('sha256').update(fs.readFileSync('public/world/manifest.json')).digest('hex');
assert.equal(digest(),review.runtime_manifest_sha256);
const browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox','--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']});
const page=await browser.newPage({viewport:{width:768,height:768}}),errors=[],captures=[];
page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
try {
 await page.goto('http://127.0.0.1:5175/world.html');await page.waitForFunction(()=>window.atlas?.focusBounds,{}, {timeout:120000});
 // Invalid bounds must fail before changing current geographic inspection state.
 const before=await page.evaluate(()=>window.atlas.stats().originUTM);
 for(const bounds of [[0,0,0,0],[0,0,100,200],[0,0,5000,5000]]) {
  assert.equal(await page.evaluate(async b=>{try{await window.atlas.focusBounds(b);return false;}catch{return true;}},bounds),true);
 }
 assert.deepEqual(await page.evaluate(()=>window.atlas.stats().originUTM),before);
 for(const c of review.cases) {
  const metadata=await page.evaluate(async bounds=>window.atlas.focusBounds(bounds),c.metadata.map_bounds);
  assert.deepEqual(metadata.bounds,c.metadata.map_bounds);assert.deepEqual(metadata.pixels,[768,768]);
  assert.deepEqual([...metadata.sectors].sort(),[...c.metadata.sectors].sort());
  await page.waitForTimeout(120);
  const png=await page.evaluate(()=>window.atlas.screenshot()),stats=await page.evaluate(()=>window.atlas.stats());
  assert.equal(stats.pending,0);assert.deepEqual(stats.errors,[]);assert.ok(stats.triangles>0);assert.equal(stats.inferred.visibleFragments,0);
  fs.writeFileSync(`${root}/${c.id}/generated.png`,Buffer.from(png.split(',')[1],'base64'));
  const record={id:c.id,date:new Date().toISOString(),renderer:'Cloud Chromium / ANGLE SwiftShader software WebGL',...metadata,stats};
  fs.writeFileSync(`${root}/${c.id}/capture.json`,JSON.stringify(record,null,2));captures.push(record);
  console.log('CAPTURE',c.id,metadata.sectors.length,stats.drawCalls,stats.triangles);
 }
 await page.evaluate(()=>window.atlas.visit(80.242,12.846));await page.selectOption('#mode','fly');
 await page.locator('#canvas canvas').click({position:{x:650,y:500}});
 const a=await page.evaluate(()=>window.atlas.stats().cameraPosition);await page.keyboard.down('KeyW');await page.waitForTimeout(250);await page.keyboard.up('KeyW');
 const b=await page.evaluate(()=>window.atlas.stats().cameraPosition);assert.ok(Math.hypot(...a.map((v,i)=>v-b[i]))>1);
 await page.evaluate(()=>window.dispatchEvent(new Event('blur')));assert.deepEqual(await page.evaluate(()=>window.atlas.stats().heldKeys),[]);
 assert.deepEqual(errors,[]);assert.equal(digest(),review.runtime_manifest_sha256);
 fs.writeFileSync(`${root}/browser.json`,JSON.stringify({date:new Date().toISOString(),capture_count:captures.length,invalid_bounds_rejected:true,exploration_recovery:true,blur_cleared:true,runtime_manifest_sha256:digest(),errors,captures},null,2));
} finally {await browser.close();}
