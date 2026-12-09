import {chromium} from 'playwright';
import fs from 'node:fs';
const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',headless:true,args:['--no-sandbox','--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']});
const page=await browser.newPage({viewport:{width:1280,height:900}}),errors=[],views=[];
page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
await page.goto('http://127.0.0.1:5175/world.html');await page.waitForFunction(()=>window.atlas,{}, {timeout:120000});
for(const [name,lon,lat] of [['western-coverage-edge',80.1805,13.04],['northern-coastal-edge',80.299,13.119]]){
 await page.evaluate(async({lon,lat})=>window.atlas.visit(lon,lat),{lon,lat});await page.waitForTimeout(1200);
 const stats=await page.evaluate(()=>window.atlas.stats());if(stats.errors.length||!stats.triangles)throw Error('Coverage edge did not render');
 await page.screenshot({path:`data/chennai/validation/browser/${name}.png`});views.push({name,lon,lat,stats});
}
if(errors.length)throw Error(JSON.stringify(errors));
fs.writeFileSync('data/chennai/validation/browser/coverage-edge-report.json',JSON.stringify({date:new Date().toISOString(),renderer:'Chromium SwiftShader software WebGL',views,errors,note:'Exploration camera visits to source coverage edges; geometric clipping measured separately in coverage-surface.json.'},null,2));
await browser.close();console.log('Coverage-edge browser checks passed');
