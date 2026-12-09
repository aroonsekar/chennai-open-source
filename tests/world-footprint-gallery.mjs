import {chromium} from 'playwright';
import fs from 'node:fs';
import assert from 'node:assert/strict';
const out='data/chennai/validation/southern-conflicts/browser';fs.mkdirSync(out,{recursive:true});
const browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox','--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']});
const page=await browser.newPage({viewport:{width:1360,height:920}}),errors=[];
page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
try {
 await page.goto('http://127.0.0.1:5175/world.html');await page.waitForFunction(()=>window.atlas,{}, {timeout:120000});
 const href=await page.locator('a[href="/world/footprint-conflicts/south-01/"]').getAttribute('href');assert.ok(href);
 await page.goto(`http://127.0.0.1:5175${href}`);await page.locator('h1').filter({hasText:'Source conflicts, kept visible.'}).waitFor();
 await page.locator('img').evaluateAll(imgs=>imgs.forEach(i=>i.loading='eager'));await page.waitForFunction(()=>Array.from(document.images).every(i=>i.complete&&i.naturalWidth===768));
 assert.equal(await page.locator('article').count(),14);assert.equal(await page.locator('img').count(),70);
 assert.match(await page.locator('aside').innerText(),/physical resolution is pending/);
 const links=await page.evaluate(async()=>{const paths=[...document.querySelectorAll('a[href$=".json"]')].map(a=>a.href);for(const url of paths){const r=await fetch(url);if(!r.ok)throw Error(url);await r.json();}return paths.length;});assert.equal(links,fs.existsSync('public/world/footprint-conflicts/south-01/reference-lineage.json')?61:60);
 await page.screenshot({path:`${out}/gallery-desktop.png`});
 await page.setViewportSize({width:390,height:844});assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);await page.screenshot({path:`${out}/gallery-mobile.png`});
 assert.deepEqual(errors,[]);fs.writeFileSync(`${out}/gallery.json`,JSON.stringify({date:new Date().toISOString(),cases:14,images:70,json_links:links,entry_link_verified:true,mobile_width:390,no_horizontal_overflow:true,errors},null,2));console.log('Gallery passed: 14 cases / 70 images /',links,'JSON links');
} finally {await browser.close();}
