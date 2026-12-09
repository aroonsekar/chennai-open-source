import {chromium} from 'playwright';
import fs from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const publicMode=process.env.WORLD_INDEX_PUBLIC==='1';
const out='data/chennai/validation/render-cost-01/exact-index'+(publicMode?'/public':'');fs.mkdirSync(`${out}/maps`,{recursive:true});
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox','--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']});
const page=await browser.newPage({viewport:{width:768,height:768}}),errors=[],rows=[];
page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
try {
 await page.goto('http://127.0.0.1:5175/world.html'+(publicMode?'':'?geometry=exact-index'));await page.waitForFunction(()=>window.atlas,{}, {timeout:120000});
 assert.match((await page.evaluate(()=>window.atlas.stats())).geometryIndexing,/exact Float32/);
 const manifest=await page.evaluate(()=>window.atlas.manifest);
 for(const sector of manifest.sectors){
  await page.evaluate(id=>window.atlas.focusSector(id,true),sector.id);
  await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
  const stats=await page.evaluate(()=>window.atlas.stats());assert.equal(stats.resident,1);assert.deepEqual(stats.errors,[]);
  const uri=await page.evaluate(()=>window.atlas.screenshot()),bytes=Buffer.from(uri.split(',')[1],'base64');
  if(!publicMode)fs.writeFileSync(`${out}/maps/${sector.id}.png`,bytes);
  const row={id:sector.id,actual_sha256:sha(bytes),accepted_sha256:sha(fs.readFileSync(`data/chennai/validation/${sector.id}/generated.png`))};row.identical=row.actual_sha256===row.accepted_sha256;rows.push(row);
  if(rows.length%20===0)console.log('INDEXED WEBGL MAPS',rows.length);
 }
 const report={sectors:rows.length,identical:rows.filter(r=>r.identical).length,failed:rows.filter(r=>!r.identical),rows,errors,method:(publicMode?'Default production indexed renderer, ':'Experimental exact-index renderer flag, ')+'production source payloads, north-up matched 2km/768² actual WebGL captures versus accepted expanded-geometry captures. No teleport/driving claim.'};
 fs.writeFileSync(`${out}/map-identity.json`,JSON.stringify(report,null,2));assert.deepEqual(errors,[]);assert.deepEqual(report.failed,[]);console.log('ALL INDEXED MAPS IDENTICAL',rows.length);
}finally{await browser.close();}
