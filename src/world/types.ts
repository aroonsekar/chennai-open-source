import type { RoadCatalogue, RoadCollider } from "./roads/types";
export type Ring = number[][];
export interface Surface {
  elevations?: number[][];
  kind: string;
  rings: Ring[];
  height: number;
  color: string;
  id?: string;
}
export interface Building {
  rings: Ring[];
  height: number;
  height_source: string;
  min_height?: number;
  min_height_source?: string;
  type?: string;
  color_index: number;
  id: string;
  name?: string;
}
export interface LandmarkStudy {
  id: string;
  name: string;
  height_source: string;
  parts: {
    rings: Ring[];
    bottom: number;
    top: number;
    color: string;
    triangles?: number[][];
    indices?: number[];
    roof?: { center: number[]; angle: number; halfAngle: number; rise: number };
  }[];
}
export interface TriangleLayer {
  positions: number[];
  indices?: number[];
  color: string;
}
export interface SectorData {
  roadCatalogue?: RoadCatalogue;
  roadDecorCollision?: RoadCollider;
  terrainSurface?: Ring[][];
  terrainMesh?: TriangleLayer[];
  terrainWalls?: TriangleLayer[];
  groundSurfaceCuts?: Record<string, Ring[][]>;
  // Source topology preserved; visual elevations are inferred and independently validated.
  roadMesh?: TriangleLayer[];
  landmarkStudies?: LandmarkStudy[];
  coverage?: Ring[][];
  id: string;
  origin: number[];
  bounds: number[];
  surfaces: Surface[];
  buildings: Building[];
  buildingParts?: Building[];
  buildingCuts?: Record<string, Ring[][]>;
  lines: {
    kind: string;
    points: Ring;
    name?: string;
    id: string;
    tags: Record<string, string>;
  }[];
  trees: number[][];
}
export interface SectorInfo {
  id: string;
  origin: number[];
  bounds: number[];
  bbox: number[];
  bytes: number;
  compressedBytes?: number;
  buildings: number;
  status: string;
  area_km2: number;
}
export interface Landmark {
  featured?: boolean;
  display_name?: string;
  geometry_role?: string;
  inside_generated_core?: boolean;
  id: string;
  name: string;
  xy: number[];
  lonlat: number[];
  footprint_id?: string;
  model_status: string;
}
export interface Manifest {
  coverage_label?: string;
  featured_landmarks?: string[];
  sectors: SectorInfo[];
  landmarks: Landmark[];
  default: number[];
  master_status: string;
  projection_controls: { lon: number; lat: number; xy: number[] }[];
}
