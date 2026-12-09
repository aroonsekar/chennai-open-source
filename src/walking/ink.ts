import * as T from "three";
import type { SectorData } from "../world/types";
/** One nearby outline batch; visual overlay only, never a change to source geometry. */
export class StreetInk {
  readonly lines = new T.LineSegments(
    new T.BufferGeometry(),
    new T.LineBasicMaterial({
      color: "#596961",
      transparent: true,
      opacity: 0.55,
    }),
  );
  private lastX = Infinity;
  private lastZ = Infinity;
  private revision = -1;
  constructor(scene: T.Scene) {
    scene.add(this.lines);
  }
  update(
    x: number,
    z: number,
    rx: number,
    rz: number,
    origin: number[],
    revision: number,
    ids: Iterable<string>,
    cache: Map<string, SectorData>,
  ) {
    this.lines.position.set(-rx, 0, -rz);
    if (
      Math.hypot(x - this.lastX, z - this.lastZ) < 15 &&
      this.revision === revision
    )
      return;
    this.lastX = x;
    this.lastZ = z;
    this.revision = revision;
    const positions: number[] = [];
    for (const id of ids) {
      const data = cache.get(id);
      if (!data) continue;
      const ox = data.origin[0] - origin[0],
        oz = origin[1] - data.origin[1];
      for (const b of [...data.buildings, ...(data.buildingParts ?? [])]) {
        if (
          !b.rings[0].some((p) => Math.hypot(p[0] + ox - x, p[1] + oz - z) < 85)
        )
          continue;
        // Custom landmark silhouettes belong to their own renderer, so do not outline their coarse parents.
        if (
          data.landmarkStudies?.some((s) => s.id === b.id) ||
          data.buildingCuts?.[String(data.buildings.indexOf(b))]
        )
          continue;
        const bottom = (b.min_height ?? 0) + 0.3,
          top = b.height + 0.3;
        for (const ring of b.rings)
          for (let i = 1; i < ring.length; i++) {
            const a = ring[i - 1],
              c = ring[i];
            positions.push(
              a[0] + ox,
              top,
              a[1] + oz,
              c[0] + ox,
              top,
              c[1] + oz,
              a[0] + ox,
              bottom,
              a[1] + oz,
              a[0] + ox,
              top,
              a[1] + oz,
            );
          }
      }
    }
    this.lines.geometry.dispose();
    this.lines.geometry = new T.BufferGeometry();
    this.lines.geometry.setAttribute(
      "position",
      new T.Float32BufferAttribute(positions, 3),
    );
    this.lines.geometry.computeBoundingSphere();
  }
}
