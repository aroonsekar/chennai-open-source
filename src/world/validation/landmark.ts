import * as T from "three";
import { buildSector, disposeSector } from "../rendering/sector";
import type { SectorData } from "../types";
/** Export actual ordered triangle positions, including indexed final meshes. */
export function trianglePositions(geometry: T.BufferGeometry): number[] {
  const positions = geometry.getAttribute("position");
  const index = geometry.getIndex();
  const count = index?.count ?? positions.count;
  const values = new Array<number>(count * 3);
  for (let i = 0; i < count; i++) {
    const vertex = index ? index.getX(i) : i;
    values[i * 3] = positions.getX(vertex);
    values[i * 3 + 1] = positions.getY(vertex);
    values[i * 3 + 2] = positions.getZ(vertex);
  }
  return values;
}
/** Test-only matched-bounds view of actual 3D study geometry, no source-polygon fallback. */
export async function renderLandmarkValidation(
  sector: string,
  ids: string[],
  boundsId: string,
) {
  const data: SectorData = await (await fetch(`/world/${sector}.json`)).json();
  const parent = data.buildings.find((b) => b.id === boundsId)!;
  const xs = parent.rings[0].map((p) => p[0]),
    zs = parent.rings[0].map((p) => p[1]);
  const cx = (Math.min(...xs) + Math.max(...xs)) / 2,
    cz = (Math.min(...zs) + Math.max(...zs)) / 2,
    size = 200;
  const bounds = [cx - size / 2, cz - size / 2, cx + size / 2, cz + size / 2];
  const root = buildSector({
    ...data,
    buildings: data.buildings.filter((b) => ids.includes(b.id)),
    buildingParts: [],
    landmarkStudies: [],
    surfaces: [],
    lines: [],
    trees: [],
    roadMesh: [],
    terrainSurface: [],
    terrainMesh: [],
    terrainWalls: [],
  });
  const parentMaterial = new T.MeshBasicMaterial({
      color: "#b9cbd0",
      side: T.DoubleSide,
    }),
    studyMaterial = new T.MeshBasicMaterial({
      color: "#c99e83",
      side: T.DoubleSide,
    });
  const meshes: Record<string, number[]> = {};
  root.traverse((o) => {
    if (o instanceof T.Mesh) {
      o.material =
        o.name === "landmark-studies" ? studyMaterial : parentMaterial;
      meshes[o.name] = trianglePositions(o.geometry);
    }
  });
  const scene = new T.Scene();
  scene.background = new T.Color("#e8e1cb");
  scene.add(root);
  const camera = new T.OrthographicCamera(
    -size / 2,
    size / 2,
    size / 2,
    -size / 2,
    1,
    2000,
  );
  camera.position.set(cx, 1000, cz);
  camera.up.set(0, 0, -1);
  camera.lookAt(cx, 0, cz);
  const renderer = new T.WebGLRenderer({
    antialias: false,
    preserveDrawingBuffer: true,
  });
  renderer.setSize(768, 768);
  renderer.setPixelRatio(1);
  renderer.outputColorSpace = T.SRGBColorSpace;
  renderer.render(scene, camera);
  const result = {
    image: renderer.domElement.toDataURL(),
    bounds,
    origin: data.origin,
    meshes,
    triangles: renderer.info.render.triangles,
    drawCalls: renderer.info.render.calls,
  };
  disposeSector(root);
  parentMaterial.dispose();
  studyMaterial.dispose();
  renderer.dispose();
  return result;
}
