import type { Building } from "../types";
import { senateData } from "./senate-data";
import { studyGeometry } from "./study";
export { senateData };
/** Fail closed if a future source revision changes the footprint or sector. */
export function senateGeometry(b: Building, origin: number[]) {
  if (
    b.id !== senateData.source_id ||
    origin.some((v, i) => Math.abs(v - senateData.origin[i]) > 0.001) ||
    JSON.stringify(b.rings) !== JSON.stringify(senateData.source_rings)
  )
    return null;
  return studyGeometry(senateData.study);
}
