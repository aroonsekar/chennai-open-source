import type { TriangleLayer } from "../types";
export type XY = [number, number];
export interface RoadNode {
  id: string;
  kind: string;
  xy: XY;
  station: number;
  distance: number;
  tags: Record<string, string>;
}
export interface RoadRow {
  line: number;
  width: number;
  widthSource: string;
  phase: number;
  junctions: number[][];
  features: RoadNode[];
  markings: string;
  sidewalk: string;
}
export interface RoadCatalogue {
  version: number;
  id: string;
  roads: RoadRow[];
}
export interface RoadCollider {
  floors: TriangleLayer[];
  poles: { x: number; z: number; y: number }[];
}
export interface RoadLayout {
  paint: number[];
  wear: number[];
  wearColors: number[];
  signals: { id: string; x: number; z: number; y: number; yaw: number }[];
  medians: {
    x: number;
    z: number;
    y: number;
    yaw: number;
    width: number;
    length: number;
    source: string[];
  }[];
  collider: RoadCollider;
  stats: Record<string, number>;
}
