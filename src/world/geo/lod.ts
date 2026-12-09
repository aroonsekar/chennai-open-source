import type { Ring } from "../types";
export function distanceToBounds(x: number, y: number, bounds: number[]) {
  return Math.hypot(Math.max(bounds[0] - x, 0, x - bounds[2]), Math.max(bounds[1] - y, 0, y - bounds[3]));
}
export function footprintNear(ring: Ring, center: number[], radius: number) {
  let minX = Infinity, minZ = Infinity, maxX = -Infinity, maxZ = -Infinity;
  for (const [x, z] of ring) {
    minX = Math.min(minX, x); minZ = Math.min(minZ, z);
    maxX = Math.max(maxX, x); maxZ = Math.max(maxZ, z);
  }
  return distanceToBounds(center[0], center[1], [minX, minZ, maxX, maxZ]) <= radius;
}
