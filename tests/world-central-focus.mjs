import {chromium} from 'playwright';
import fs from 'node:fs';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
const root='data/chennai/focus/central-neighbourhoods',focus=JSON.parse(fs.readFileSync(`${root}/focus.json`)),out=`${root}/browser`;
fs.mkdirSync(out,{recursive:true});fs.mkdirSync(`${out}/maps`,{recursive:true});
const browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox','--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']});
const page=await browser.newPage({viewport:{width:1280,height:900}}),errors=[],visits=[],captures=[];
page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
const settled=async()=>page.waitForFunction(()=>window.atlas.stats().pending===0&&window.atlas.stats().resident>0&&window.atlas.stats().triangles>0);
try{
 await page.goto('http://127.0.0.1:5175/world.html');await page.waitForFunction(()=>window.atlas,{}, {timeout:120000});await settled();
 assert.equal(await page.locator('#neighbourhood option').count(),16);assert.ok(!(await page.locator('#neighbourhood').textContent()).includes('Valasaravakkam'));
 for(const area of focus.areas){
  await page.selectOption('#neighbourhood',area.id);
  await page.waitForFunction(xy=>Math.hypot(...window.atlas.stats().originUTM.map((v,i)=>v-xy[i]))<.001,area.xy);await settled();
  const timing=await page.evaluate(()=>new Promise(resolve=>{const times=[];let last;function tick(now){if(last!==undefined)times.push(now-last);last=now;if(times.length<30)requestAnimationFrame(tick);else{times.sort((a,b)=>a-b);resolve({frames:times.length,mean:times.reduce((a,b)=>a+b,0)/times.length,median:times[15],p95:times[28]})}}requestAnimationFrame(tick)}));
  const stats=await page.evaluate(()=>window.atlas.stats());assert.deepEqual(stats.errors,[]);assert.ok(stats.resident<=4);
  await page.screenshot({path:`${out}/${area.id}.png`});visits.push({id:area.id,name:area.name,timing,...stats});console.log('AREA',area.id,stats.triangles,timing.mean.toFixed(1));
 }
 await page.selectOption('#neighbourhood','mylapore');await settled();await page.selectOption('#quality','medium');await settled();await page.waitForTimeout(500);await page.screenshot({path:`${out}/mylapore-medium.png`});
 await page.selectOption('#mode','fly');await settled();await page.keyboard.down('KeyW');await page.waitForTimeout(200);await page.evaluate(()=>window.dispatchEvent(new Event('blur')));assert.deepEqual(await page.evaluate(()=>window.atlas.stats().heldKeys),[]);await page.keyboard.up('KeyW');
 await page.evaluate(()=>{Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});document.dispatchEvent(new Event('visibilitychange'))});const paused=await page.evaluate(()=>window.atlas.stats());await page.waitForTimeout(100);assert.equal(await page.evaluate(()=>window.atlas.stats().frames),paused.frames);assert.equal(paused.paused,true);await page.evaluate(()=>{delete document.hidden;document.dispatchEvent(new Event('visibilitychange'))});await page.waitForTimeout(150);assert.ok(await page.evaluate(n=>!window.atlas.stats().paused&&window.atlas.stats().frames>n,paused.frames));
 await page.selectOption('#mode','orbit');await settled();await page.setViewportSize({width:390,height:844});await page.waitForFunction(()=>document.querySelector('#canvas canvas').style.width===innerWidth+'px');assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 const before=await page.evaluate(()=>window.atlas.stats().cameraPosition);const cdp=await page.context().newCDPSession(page);await cdp.send('Emulation.setTouchEmulationEnabled',{enabled:true,maxTouchPoints:5});await cdp.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x:230,y:340,id:1}]});await cdp.send('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:[{x:310,y:420,id:1}]});await cdp.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});await page.waitForTimeout(250);assert.notDeepEqual(await page.evaluate(()=>window.atlas.stats().cameraPosition),before);await page.screenshot({path:`${out}/mobile.png`});await page.locator('#toggle').click();await page.screenshot({path:`${out}/mobile-menu.png`});
 await page.setViewportSize({width:768,height:768});await page.waitForFunction(()=>document.querySelector('#canvas canvas').style.width===innerWidth+'px');
 for(const id of focus.sectors){await page.evaluate(id=>window.atlas.focusSector(id,true),id);const stats=await page.evaluate(()=>window.atlas.stats());assert.equal(stats.resident,1);assert.ok(stats.triangles>0);assert.deepEqual(stats.errors,[]);const png=await page.evaluate(()=>window.atlas.screenshot());const bytes=Buffer.from(png.split(',')[1],'base64');fs.writeFileSync(`${out}/maps/${id}.png`,bytes);const sha=b=>crypto.createHash('sha256').update(b).digest('hex');const actual=sha(bytes),previous=sha(fs.readFileSync(`data/chennai/validation/${id}/generated.png`));captures.push({id,sha256:actual,previous_sha256:previous,identical:actual===previous});assert.equal(actual,previous,`Actual geographic render changed: ${id}`)}
 assert.deepEqual(errors,[]);fs.writeFileSync(`${out}/report.json`,JSON.stringify({method:'Production public payloads; actual neighbourhood selector for 16 exploration visits. Separate atlas.focusSector diagnostic captures compare 40 exact source-map bounds; those captures are not keyboard travel. Cloud ANGLE SwiftShader software WebGL, not hardware/mobile certification.',visits,captures,controls:{touch:true,resize:true,blur:true,syntheticVisibility:true},errors},null,2));console.log('CENTRAL FOCUS PASS',visits.length,captures.length);
}finally{await browser.close()}
