import * as T from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import type { SectorData } from "../types";
import { roadLayout } from "./layout";
import { paint, wear, furniture } from "./materials";
function tint(g: T.BufferGeometry, c: string) {
  const rgb = new T.Color(c),
    a = new Float32Array(g.getAttribute("position").count * 3);
  for (let i = 0; i < a.length; i += 3) {
    a[i] = rgb.r;
    a[i + 1] = rgb.g;
    a[i + 2] = rgb.b;
  }
  g.setAttribute("color", new T.BufferAttribute(a, 3));
  g.deleteAttribute("uv");
  return g;
}
function box(
  x: number,
  y: number,
  z: number,
  w: number,
  h: number,
  d: number,
  c: string,
) {
  const g = new T.BoxGeometry(w, h, d).toNonIndexed();
  g.translate(x, y, z);
  return tint(g, c);
}
function signalGeometry() {
  const gs: T.BufferGeometry[] = [];
  for (let i = 0; i < 8; i++) {
    const g = new T.CylinderGeometry(0.055, 0.065, 0.35, 8).toNonIndexed();
    g.translate(0, 0.175 + i * 0.35, 0);
    gs.push(tint(g, i % 2 ? "#d9b43e" : "#344548"));
  }
  gs.push(
    box(0, 2.85, 0, 0.34, 0.98, 0.25, "#28393c"),
    box(0, 2.85, 0.125, 0.4, 1.04, 0.025, "#d8dbca"),
  );
  for (let i = 0; i < 3; i++) {
    gs.push(box(0, 3.16 - i * 0.3, -0.19, 0.32, 0.04, 0.25, "#233639"));
    const g = new T.CylinderGeometry(0.105, 0.105, 0.018, 10).toNonIndexed();
    g.rotateX(Math.PI / 2);
    g.translate(0, 3.13 - i * 0.3, -0.14);
    gs.push(tint(g, ["#f77559", "#534b32", "#2e514b"][i]));
  }
  const merged = mergeGeometries(gs)!;
  gs.forEach((g) => g.dispose());
  return merged;
}
// Shared model is cloned per sector so ordinary sector disposal owns every GPU allocation.
const signalModel = signalGeometry();
export function buildRoadDecor(
  data: SectorData,
  center: number[],
  radius: number,
) {
  const layout = roadLayout(data, center, Math.min(radius, 360)),
    root = new T.Group();
  root.name = "road-details";
  root.userData.stats = layout.stats;
  data.roadDecorCollision = layout.collider;
  for (const [name, positions, material, colors] of [
    ["road-paint", layout.paint, paint, undefined],
    ["road-wear", layout.wear, wear, layout.wearColors],
  ] as const) {
    if (!positions.length) continue;
    const g = new T.BufferGeometry();
    g.setAttribute("position", new T.Float32BufferAttribute(positions, 3));
    g.computeVertexNormals();
    if (colors)
      g.setAttribute("color", new T.Float32BufferAttribute(colors, 3));
    g.computeBoundingSphere();
    const m = new T.Mesh(g, material);
    m.name = name;
    root.add(m);
  }
  if (layout.signals.length) {
    const mesh = new T.InstancedMesh(
        signalModel.clone(),
        furniture,
        layout.signals.length,
      ),
      m = new T.Matrix4(),
      q = new T.Quaternion(),
      v = new T.Vector3(),
      s = new T.Vector3(1, 1, 1);
    layout.signals.forEach((p, i) => {
      q.setFromAxisAngle(T.Object3D.DEFAULT_UP, p.yaw);
      m.compose(v.set(p.x, p.y, p.z), q, s);
      mesh.setMatrixAt(i, m);
    });
    mesh.computeBoundingSphere();
    mesh.name = "road-signals";
    root.add(mesh);
  }
  if (layout.medians.length) {
    const gs: T.BufferGeometry[] = [];
    for (const p of layout.medians) {
      const matrix = new T.Matrix4().makeRotationY(p.yaw);
      matrix.setPosition(p.x, 0, p.z);
      const base = -0.25,
        height = p.y + 0.18 - base;
      const top = box(0, p.y + 0.2, 0, p.width, 0.04, p.length, "#c7c8ad");
      top.applyMatrix4(matrix);
      gs.push(top);
      for (let z = -p.length / 2; z < p.length / 2; z += 1) {
        const g = box(
          0,
          base + height / 2,
          z + 0.5,
          p.width,
          height,
          1,
          Math.round(z + p.length / 2) % 2 ? "#d7b64d" : "#34474a",
        );
        g.applyMatrix4(matrix);
        gs.push(g);
      }
    }
    const g = mergeGeometries(gs)!;
    gs.forEach((x) => x.dispose());
    const m = new T.Mesh(g, furniture);
    m.name = "road-medians";
    root.add(m);
  }
  return root;
}
