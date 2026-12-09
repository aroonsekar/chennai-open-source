import { chromium } from 'playwright';
import fs from 'node:fs';
import assert from 'node:assert/strict';
const browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox']});
const page=await browser.newPage({viewport:{width:1280,height:900}}),errors=[];
page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
const out='data/chennai/expansion/south-02/profiles/browser';
try {
 await page.goto('http://127.0.0.1:5175/world/expansion/south-02/');
 assert.equal(await page.locator('article').count(),35);
 assert.equal(await page.evaluate(()=>document.characterSet),'UTF-8');
 const images=await page.locator('img').evaluateAll(async items=>Promise.all(items.map(async im=>{im.loading='eager';await im.decode();return [im.naturalWidth,im.naturalHeight];})));
 assert.equal(images.length,141);assert.ok(images.slice(1).every(([w,h])=>w===768&&h===768));
 const links=await page.locator('a[href$=".json"]').evaluateAll(a=>a.map(e=>e.href));
 for(const href of links){const r=await page.request.get(href);assert.ok(r.ok(),href);assert.ok(await r.json());}
 await page.screenshot({path:`${out}/gallery-desktop.png`});
 await page.setViewportSize({width:390,height:844});assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 await page.screenshot({path:`${out}/gallery-mobile.png`});assert.deepEqual(errors,[]);
 fs.writeFileSync(`${out}/gallery-browser.json`,JSON.stringify({cells:35,images:images.length,json_links:links.length,desktop:[1280,900],mobile:[390,844],overflow:false,errors},null,2));console.log('SOUTH02 GALLERY PASS',images.length,links.length);
} finally {await browser.close();}
