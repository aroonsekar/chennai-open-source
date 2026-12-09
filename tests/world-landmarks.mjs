import { chromium } from 'playwright';
import fs from 'node:fs';
import proj4 from 'proj4';
const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',headless:true,args:['--no-sandbox','--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']});
const page=await browser.newPage({viewport:{width:1280,height:900}}),errors=[];
page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
await page.goto('http://127.0.0.1:5175/world.html');await page.waitForFunction(()=>window.atlas,{}, {timeout:120000});
const highlights=await page.locator('#landmark optgroup[label="Chennai highlights"] option').count();
if(highlights!==17)throw Error(`Expected 17 source highlights, got ${highlights}`);
await page.selectOption('#landmark','w208567697');await page.waitForTimeout(1500);
await page.mouse.move(850,450);
for(let i=0;i<11;i++){await page.mouse.wheel(0,-240);await page.waitForTimeout(100);}
await page.waitForTimeout(800);
await page.screenshot({path:'data/chennai/validation/browser/kapaleeshwarar-study.png'});
const stats=await page.evaluate(()=>window.atlas.stats());
if(stats.errors.length||errors.length)throw Error(JSON.stringify({errors,stats}));
const [lon,lat]=proj4('+proj=utm +zone=44 +datum=WGS84 +units=m +no_defs','EPSG:4326',[421850.5,1441640]);
await page.evaluate(async({lon,lat})=>window.atlas.visit(lon,lat),{lon,lat});await page.waitForTimeout(1200);
await page.mouse.move(850,450);
for(let i=0;i<28;i++){await page.mouse.wheel(0,-240);await page.waitForTimeout(80);}
await page.waitForTimeout(600);
await page.screenshot({path:'data/chennai/validation/browser/tagged-canopy.png'});
const canopyStats=await page.evaluate(()=>window.atlas.stats());
if(canopyStats.errors.length||errors.length)throw Error(JSON.stringify({errors,canopyStats}));
fs.writeFileSync('data/chennai/validation/browser/landmark-report.json',JSON.stringify({date:new Date().toISOString(),highlights,interaction:'actual landmark select and wheel zoom; architectural screenshot requires visual review',renderer:'Chromium SwiftShader software WebGL',stats,canopyStats,errors},null,2));
await browser.close();console.log('Landmark browser check passed');
