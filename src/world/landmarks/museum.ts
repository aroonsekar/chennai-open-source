import type { Building } from "../types";
import { museumData } from "./museum-data";
import { studyGeometry } from "./study";

export { museumData };
function sameOrigin(origin: number[]) {
  return origin.every(
    (value, i) => Math.abs(value - museumData.origin[i]) < 0.001,
  );
}
export function museumStudyAvailable(buildings: Building[], origin: number[]) {
  const child = buildings.find((b) => b.id === museumData.source_id),
    parent = buildings.find((b) => b.id === museumData.parent_id);
  return (
    sameOrigin(origin) &&
    !!child &&
    !!parent &&
    JSON.stringify(child.rings) === JSON.stringify(museumData.source_rings) &&
    JSON.stringify(parent.rings) ===
      JSON.stringify(museumData.parent_source_rings)
  );
}
export function museumParentRings(b: Building, origin: number[]) {
  return b.id === museumData.parent_id &&
    sameOrigin(origin) &&
    JSON.stringify(b.rings) === JSON.stringify(museumData.parent_source_rings)
    ? museumData.parent_rings
    : undefined;
}
export function museumTheatreGeometry(b: Building, origin: number[]) {
  if (
    b.id !== museumData.source_id ||
    !sameOrigin(origin) ||
    JSON.stringify(b.rings) !== JSON.stringify(museumData.source_rings)
  )
    return null;
  return studyGeometry(museumData.study);
}
