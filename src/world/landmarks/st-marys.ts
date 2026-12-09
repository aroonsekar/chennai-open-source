import type { Building } from "../types";
import { stMarysData } from "./st-marys-data";
import { studyGeometry } from "./study";
export { stMarysData };
/** Fail closed on a revised source footprint or coordinate origin. */
export function stMarysGeometry(b: Building, origin: number[]) {
  if (
    b.id !== stMarysData.source_id ||
    origin.some((v, i) => Math.abs(v - stMarysData.origin[i]) > 0.001) ||
    JSON.stringify(b.rings) !== JSON.stringify(stMarysData.source_rings)
  )
    return null;
  return studyGeometry(stMarysData.study);
}
