import * as T from "three";
/** Meter-locked procedural grain, no downloaded imagery and no repeating UV stretch at bends. */
export const asphalt = new T.MeshLambertMaterial({
  color: "#424c62",
  side: T.DoubleSide,
});
asphalt.onBeforeCompile = (shader) => {
  shader.vertexShader =
    "attribute vec2 roadUV; varying vec2 vRoadUV;\n" + shader.vertexShader;
  shader.vertexShader = shader.vertexShader.replace(
    "#include <begin_vertex>",
    "#include <begin_vertex>\nvRoadUV = roadUV;",
  );
  shader.fragmentShader =
    "varying vec2 vRoadUV; float roadHash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}\n" +
    shader.fragmentShader;
  shader.fragmentShader = shader.fragmentShader.replace(
    "#include <color_fragment>",
    `#include <color_fragment>
 float grain=roadHash(floor(vRoadUV*18.0));
 float fade=1.0-smoothstep(0.025,0.13,max(fwidth(vRoadUV.x),fwidth(vRoadUV.y)));
 vec2 cell=floor(vRoadUV*0.18); vec2 f=fract(vRoadUV*0.18); f=f*f*(3.0-2.0*f);
 float broad=mix(mix(roadHash(cell),roadHash(cell+vec2(1,0)),f.x),mix(roadHash(cell+vec2(0,1)),roadHash(cell+vec2(1,1)),f.x),f.y);
 diffuseColor.rgb *= 0.94 + broad*0.12 + (grain-0.5)*0.09*fade;
 `,
  );
};
asphalt.customProgramCacheKey = () => "chennai-asphalt-v1";
export const paint = new T.MeshBasicMaterial({
  color: "#e6e5c9",
  side: T.DoubleSide,
  polygonOffset: true,
  polygonOffsetFactor: -1,
  polygonOffsetUnits: -1,
});
paint.onBeforeCompile = (shader) => {
  shader.vertexShader = "varying vec3 vPaintPosition;\n" + shader.vertexShader;
  shader.vertexShader = shader.vertexShader.replace(
    "#include <begin_vertex>",
    "#include <begin_vertex>\nvPaintPosition=position;",
  );
  shader.fragmentShader =
    "varying vec3 vPaintPosition;\n" + shader.fragmentShader;
  shader.fragmentShader = shader.fragmentShader.replace(
    "#include <color_fragment>",
    `#include <color_fragment>
 float chip=fract(sin(dot(floor(vPaintPosition.xz*23.0),vec2(12.9898,78.233)))*43758.5453);
 float fade=1.0-smoothstep(0.02,0.12,max(fwidth(vPaintPosition.x),fwidth(vPaintPosition.z)));
 diffuseColor.rgb*=1.0-step(0.965,chip)*0.32*fade;
 `,
  );
};
paint.customProgramCacheKey = () => "chennai-road-paint-v1";
export const wear = new T.MeshBasicMaterial({
  vertexColors: true,
  side: T.DoubleSide,
  polygonOffset: true,
  polygonOffsetFactor: -1,
  polygonOffsetUnits: -1,
});
export const furniture = new T.MeshLambertMaterial({ vertexColors: true });
export function roadUV(geometry: T.BufferGeometry, origin: number[]) {
  const p = geometry.getAttribute("position"),
    uv = new Float32Array(p.count * 2);
  for (let i = 0; i < p.count; i++) {
    uv[i * 2] = p.getX(i) + origin[0] - 400000;
    uv[i * 2 + 1] = origin[1] - p.getZ(i) - 1400000;
  }
  geometry.setAttribute("roadUV", new T.BufferAttribute(uv, 2));
}
