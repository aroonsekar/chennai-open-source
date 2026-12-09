import fs from 'node:fs';
import * as T from 'three';
import {buildSector,disposeSector} from '../src/world/rendering/sector';
import {trianglePositions} from '../src/world/validation/landmark';
const [root,id,out]=process.argv.slice(2);
if(!root||!/^utm44-\d+-\d+$/.test(id)||!out)throw Error('Provide candidate root, sector ID and output path');
const data=JSON.parse(fs.readFileSync(`${root}/${id}.json`,'utf8'));
const scene=buildSector({...data,surfaces:data.surfaces.filter((s:any)=>s.kind==='water'&&s.id.startsWith('sea-')),buildings:[],buildingParts:[],landmarkStudies:[],roadMesh:[],terrainSurface:[],terrainMesh:[],terrainWalls:[],lines:[],trees:[]},true);
const mesh=scene.getObjectByName('surfaces') as T.Mesh;
if(!mesh)throw Error('No actual sea geometry');
const values=trianglePositions(mesh.geometry), triangles=[];
const color=mesh.geometry.getAttribute('color'),index=mesh.geometry.getIndex(),water=new T.Color('#83b9bd');
for(let i=0;i<values.length;i+=9){
 const v=index?.getX(i/3)??i/3;
 if(Math.abs(color.getX(v)-water.r)+Math.abs(color.getY(v)-water.g)+Math.abs(color.getZ(v)-water.b)>1e-6)continue;
 const face=[];for(let j=0;j<9;j+=3)face.push([data.origin[0]+values[i+j],data.origin[1]-values[i+j+2],values[i+j+1]]);triangles.push(face)}
fs.writeFileSync(out,JSON.stringify({id,origin:data.origin,bounds:data.bounds,method:'Actual indexed Three.js sea triangles, expanded in index order from source-map mode; elevation is irrelevant to XY comparison.',triangles}));disposeSector(scene);console.log(id,triangles.length,'actual sea triangles');
