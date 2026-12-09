import type { Vector3 } from "three";

/** Rebase the horizontal render frame, preserving absolute UTM positions and
 * camera direction. No allocations occur while the current frame is nearby. */
export function rebaseOrigin(
  anchor: number[],
  camera: Vector3,
  target: Vector3,
  threshold = 4000,
) {
  if (Math.hypot(target.x, target.z) < threshold) return null;
  const dx = target.x,
    dz = target.z;
  const cameraWorld = [anchor[0] + camera.x, anchor[1] - camera.z];
  const focusWorld = [anchor[0] + target.x, anchor[1] - target.z];
  const next = [anchor[0] + dx, anchor[1] - dz];
  camera.x -= dx;
  camera.z -= dz;
  target.x -= dx;
  target.z -= dz;
  const drift = Math.max(
    Math.hypot(
      next[0] + camera.x - cameraWorld[0],
      next[1] - camera.z - cameraWorld[1],
    ),
    Math.hypot(
      next[0] + target.x - focusWorld[0],
      next[1] - target.z - focusWorld[1],
    ),
  );
  return { anchor: next, drift };
}
