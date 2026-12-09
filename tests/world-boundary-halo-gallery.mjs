import { chromium } from 'playwright';
import fs from 'node:fs';
import assert from 'node:assert/strict';
const out=process.env.WORLD_BOUNDARY_GALLERY_REPORT_ROOT??'data/chennai/expansion/boundary-halo-01/profiles';
fs.mkdirSync(out,{recursive:true});
const browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox','--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']});
const page=await browser.newPage({viewport:{width:1280,height:900}}),errors=[];
page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
try {
 await page.goto('http://127.0.0.1:5175/world.html');await page.waitForFunction(()=>window.atlas,{}, {timeout:120000});
 const href=await page.locator('a[href="/world/expansion/boundary-halo-01/"]').getAttribute('href');assert.ok(href);
 await page.goto(`http://127.0.0.1:5175${href}`);await page.locator('h1').filter({hasText:'Boundary completion'}).waitFor();
 await page.locator('img').evaluateAll(images=>images.forEach(i=>i.loading='eager'));
 await page.waitForFunction(()=>Array.from(document.images).every(i=>i.complete&&i.naturalWidth>0));
 const images=await page.locator('img').count();assert.equal(images,17);
 assert.match(await page.locator('body').innerText(),fs.existsSync('public/world/expansion/boundary-halo-01/integration.json')?/Installed in the current explorer/:/Accepted runtime integration is pending/);
 const metadata=await page.evaluate(async()=>{const links=Array.from(document.querySelectorAll('a[href$=".json"]')).map(a=>a.href);return await Promise.all(links.map(async url=>{const r=await fetch(url);if(!r.ok)throw Error(url);await r.json();return new URL(url).pathname;}));});
 await page.screenshot({path:`${out}/gallery-desktop.png`});await page.setViewportSize({width:390,height:844});
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
 await page.screenshot({path:`${out}/gallery-mobile.png`});assert.deepEqual(errors,[]);
 fs.writeFileSync(`${out}/gallery-browser.json`,JSON.stringify({date:new Date().toISOString(),images,metadata,entry_link_verified:true,mobile_width:390,no_horizontal_overflow:true,errors},null,2));
 console.log('Boundary evidence gallery',images,'images',metadata.length,'JSON links');
} finally {await browser.close();}
