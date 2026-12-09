import { asphalt, roadUV } from "../roads/materials";
import { buildRoadDecor } from "../roads/render";
import * as T from "three";
import { exactIndex } from "./exact-index";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import type { SectorData, Ring } from "../types";
import { footprintNear } from "../geo/lod";
import { stMarysGeometry } from "../landmarks/st-marys";
import { senateGeometry } from "../landmarks/senate";
import { studyGeometry } from "../landmarks/study";
import { kapaleeshwararGeometry } from "../landmarks/kapaleeshwarar";
import { santhomeDetails } from "../landmarks/santhome";
import {
  museumData,
  museumParentRings,
  museumStudyAvailable,
  museumTheatreGeometry,
} from "../landmarks/museum";
const palette = [
  "#e2bca5",
  "#e9d6b2",
  "#c3cfba",
  "#d3b8b9",
  "#d5cba4",
  "#b9cbd0",
];
export const shared = {
  surface: new T.MeshLambertMaterial({
    vertexColors: true,
    side: T.DoubleSide,
  }),
  building: new T.MeshLambertMaterial({ vertexColors: true }),
  flat: new T.MeshBasicMaterial({
    vertexColors: true,
    side: T.DoubleSide,
    toneMapped: false,
  }),
  tree: new T.MeshLambertMaterial({ color: "#689477" }),
  trunk: new T.MeshLambertMaterial({ color: "#977455" }),
  debug: new T.LineBasicMaterial({ color: "#cb5d36", depthTest: false }),
  rail: new T.LineBasicMaterial({ color: "#626d68" }),
  waterway: new T.LineBasicMaterial({ color: "#689ea4" }),
  bounds: new T.LineBasicMaterial({ color: "#efb54e", depthTest: false }),
};
// Decorative facade windows never alter source footprints or add draw calls.
shared.building.onBeforeCompile = (shader) => {
  shader.vertexShader =
    "varying vec3 vFacadePosition; varying vec3 vFacadeNormal;\n" +
    shader.vertexShader;
  shader.vertexShader = shader.vertexShader.replace(
    "#include <begin_vertex>",
    "#include <begin_vertex>\nvFacadePosition = position; vFacadeNormal = normal;",
  );
  shader.fragmentShader =
    "varying vec3 vFacadePosition; varying vec3 vFacadeNormal;\n" +
    shader.fragmentShader;
  shader.fragmentShader = shader.fragmentShader.replace(
    "#include <color_fragment>",
    `#include <color_fragment>
    float facade = 1.0 - step(0.4, abs(vFacadeNormal.y));
    float u = fract((vFacadePosition.x + vFacadePosition.z) / 3.8);
    float v = fract(vFacadePosition.y / 3.2);
    float windows = step(0.28,u) * (1.0-step(0.65,u)) * step(0.3,v) * (1.0-step(0.7,v)) * step(2.0,vFacadePosition.y) * facade;
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.22,0.35,0.34), windows * 0.55);
  `,
  );
};
const treeGeometry = new T.IcosahedronGeometry(1, 0),
  trunkGeometry = new T.CylinderGeometry(0.7, 1, 8, 5);
function shape(rings: Ring[]) {
  const s = new T.Shape(rings[0].map(([x, z]) => new T.Vector2(x, -z)));
  for (const r of rings.slice(1))
    s.holes.push(new T.Path(r.map(([x, z]) => new T.Vector2(x, -z))));
  return s;
}
function color(g: T.BufferGeometry, c: string) {
  const col = new T.Color(c),
    a = new Float32Array(g.getAttribute("position").count * 3);
  for (let i = 0; i < a.length; i += 3) {
    a[i] = col.r;
    a[i + 1] = col.g;
    a[i + 2] = col.b;
  }
  g.setAttribute("color", new T.BufferAttribute(a, 3));
  return g;
}
function merge(
  gs: T.BufferGeometry[],
  material: T.Material,
  parent: T.Group,
  name: string,
) {
  if (!gs.length) return;
  const all = gs.map((g) => {
    const out = g.index ? g.toNonIndexed() : g;
    if (out !== g) g.dispose();
    out.deleteAttribute("uv");
    return out;
  });
  const geometry = mergeGeometries(all);
  all.forEach((g) => g.dispose());
  if (geometry) {
    geometry.computeBoundingSphere();
    const mesh = new T.Mesh(geometry, material);
    mesh.name = name;
    parent.add(mesh);
  }
}
function lines(points: Ring[], y: number, material: T.Material) {
  const positions: number[] = [];
  for (const ring of points)
    for (let i = 1; i < ring.length; i++)
      positions.push(
        ring[i - 1][0],
        y,
        ring[i - 1][1],
        ring[i][0],
        y,
        ring[i][1],
      );
  const g = new T.BufferGeometry();
  g.setAttribute("position", new T.Float32BufferAttribute(positions, 3));
  return new T.LineSegments(g, material);
}
export function buildSector(
  data: SectorData,
  validation = false,
  roofOnly = false,
  detail?: { center: number[]; radius: number },
  shadowCasters = false,
  indexGeometry = true,
) {
  const root = new T.Group();
  root.name = data.id;
  const roadCasters: T.BufferGeometry[] = [];
  const surfaces: T.BufferGeometry[] = [],
    buildings: T.BufferGeometry[] = [];
  // The geographic ground ends at the acquisition envelope. The matched
  // reference map uses a neutral square background, not a claim of outer land.
  const groundRings = !validation
    ? (data.terrainSurface ?? data.coverage)
    : undefined;
  const bases =
    !validation && data.terrainMesh
      ? []
      : groundRings
        ? groundRings.map((rings) => new T.ShapeGeometry(shape(rings)))
        : [new T.PlaneGeometry(2000, 2000)];
  for (const base of bases) {
    base.rotateX(-Math.PI / 2);
    base.translate(groundRings ? 0 : 1000, -0.25, groundRings ? 0 : 1000);
    surfaces.push(color(base, "#e8e1cb"));
  }
  for (const [surfaceIndex, s] of data.surfaces.entries()) {
    if (data.roadMesh && s.kind === "roads") continue;
    const cuts = !validation
      ? data.groundSurfaceCuts?.[String(surfaceIndex)]
      : undefined;
    for (const surfaceRings of cuts ?? [s.rings]) {
      const g = new T.ShapeGeometry(shape(surfaceRings));
      g.rotateX(-Math.PI / 2);
      g.translate(
        0,
        validation
          ? s.kind === "water"
            ? 0.01
            : s.kind === "parks"
              ? 0.02
              : 0.12
          : s.height,
        0,
      );
      if (!validation && s.elevations) {
        const heights = new Map<string, number>();
        s.rings.forEach((ring, r) =>
          ring.forEach(([x, z], i) =>
            heights.set(
              `${Math.round(x * 1000)}:${Math.round(z * 1000)}`,
              s.elevations![r][i],
            ),
          ),
        );
        const positions = g.getAttribute("position");
        for (let i = 0; i < positions.count; i++) {
          const key = `${Math.round(positions.getX(i) * 1000)}:${Math.round(positions.getZ(i) * 1000)}`;
          const height = heights.get(key);
          if (height === undefined)
            throw Error(`Road profile vertex missing in ${data.id}: ${key}`);
          positions.setY(i, height);
        }
        g.computeVertexNormals();
      }
      surfaces.push(
        color(
          g,
          validation
            ? s.kind === "water"
              ? "#83b9bd"
              : s.kind === "parks"
                ? "#a7bd83"
                : "#858b85"
            : s.color,
        ),
      );
    }
  }
  const triangleLayers = [
    ...(data.roadMesh ?? []),
    ...(!validation ? (data.terrainMesh ?? []) : []),
    ...(!validation ? (data.terrainWalls ?? []) : []),
  ];
  if (triangleLayers.length) {
    for (const road of triangleLayers) {
      if (
        road.positions.length % (road.indices ? 3 : 9) ||
        (road.indices &&
          (road.indices.length % 3 ||
            road.indices.some(
              (i) =>
                !Number.isInteger(i) || i < 0 || i >= road.positions.length / 3,
            ))) ||
        road.positions.some((v) => !Number.isFinite(v))
      )
        throw Error(`Invalid triangle layer in ${data.id}`);
      let geometry = new T.BufferGeometry();
      geometry.setAttribute(
        "position",
        new T.Float32BufferAttribute(
          validation
            ? road.positions.map((v, i) => (i % 3 === 1 ? 0.12 : v))
            : road.positions,
          3,
        ),
      );
      if (road.indices) {
        geometry.setIndex(road.indices);
        const expanded = geometry.toNonIndexed();
        geometry.dispose();
        geometry = expanded;
      }
      // OSM XY winding becomes reversed when northing is mapped to -Z.
      // Road tops must face upward for normal-biased shadow sampling. Swap
      // winding only; the actual triangle vertices and geographic union stay fixed.
      if (data.roadMesh?.includes(road)) {
        const p = geometry.getAttribute("position");
        for (let i = 0; i < p.count; i += 3) {
          const ny =
            (p.getZ(i + 1) - p.getZ(i)) * (p.getX(i + 2) - p.getX(i)) -
            (p.getX(i + 1) - p.getX(i)) * (p.getZ(i + 2) - p.getZ(i));
          if (ny < 0)
            for (let axis = 0; axis < 3; axis++) {
              const value = p.getComponent(i + 1, axis);
              p.setComponent(i + 1, axis, p.getComponent(i + 2, axis));
              p.setComponent(i + 2, axis, value);
            }
        }
      }
      // Expand before normals so indexing changes transport, not faceted shading.
      geometry.computeVertexNormals();
      const target =
        !validation && data.roadMesh?.includes(road) ? roadCasters : surfaces;
      target.push(color(geometry, road.color));
    }
  }
  // OSM outlines remain intact in the source layer. Mapped parts replace their
  // covered volumes in 3D, avoiding a tall outline swallowing lower wings.
  const museumEnabled =
    museumStudyAvailable(data.buildings, data.origin) &&
    !validation &&
    !roofOnly &&
    (!detail ||
      footprintNear(museumData.source_rings[0], detail.center, detail.radius));
  const visibleBuildings = validation
    ? [...data.buildings, ...(data.buildingParts ?? [])]
    : [
        ...data.buildings.flatMap((b, i) => {
          const cuts =
            data.buildingCuts?.[String(i)] ??
            (museumEnabled ? museumParentRings(b, data.origin) : undefined);
          return cuts === undefined
            ? [b]
            : cuts.map((rings) => ({ ...b, rings }));
        }),
        ...(data.buildingParts ?? []),
      ];
  const landmarkGeometry: T.BufferGeometry[] = [];
  const canopyGeometry: T.BufferGeometry[] = [];
  for (const b of visibleBuildings) {
    const buildingRoofOnly =
      !validation &&
      (roofOnly ||
        (!!detail && !footprintNear(b.rings[0], detail.center, detail.radius)));
    if (!validation && !buildingRoofOnly) {
      const study = data.landmarkStudies?.find((study) => study.id === b.id);
      if (study) {
        landmarkGeometry.push(studyGeometry(study));
        continue;
      }
      const museum = museumEnabled
        ? museumTheatreGeometry(b, data.origin)
        : null;
      if (museum) {
        landmarkGeometry.push(museum);
        continue;
      }
      const church = stMarysGeometry(b, data.origin);
      if (church) {
        landmarkGeometry.push(church);
        continue;
      }
      const senate = senateGeometry(b, data.origin);
      if (senate) {
        landmarkGeometry.push(senate);
        continue;
      }
      const temple = kapaleeshwararGeometry(b, data.origin);
      if (temple) {
        landmarkGeometry.push(temple);
        continue;
      }
    }
    const g =
      validation || buildingRoofOnly
        ? new T.ShapeGeometry(shape(b.rings))
        : new T.ExtrudeGeometry(shape(b.rings), {
            depth: b.height - (b.min_height ?? 0),
            bevelEnabled: false,
            steps: b.id === "w211436935" ? 9 : 1,
            curveSegments: 1,
          });
    g.rotateX(-Math.PI / 2);
    g.translate(
      0,
      validation
        ? 0.3
        : buildingRoofOnly
          ? b.height
          : (b.min_height ?? 0) + 0.3,
      0,
    );
    (!validation && b.type === "roof" ? canopyGeometry : buildings).push(
      color(
        g,
        validation
          ? "#c99e83"
          : b.id === "w1115403900"
            ? "#f3eee0"
            : b.id === "r60961"
              ? "#bbc9d3"
              : palette[b.color_index],
      ),
    );
    if (!validation && !buildingRoofOnly && b.id === "w211436935") {
      // DGLL confirms the red/white scheme and 45.72 m source height.
      // Band spacing is stylised; the asymmetric source footprint sets orientation.
      const positions = g.getAttribute("position"),
        colours = g.getAttribute("color");
      const red = new T.Color("#bd6652"),
        cream = new T.Color("#f5eedb");
      for (let i = 0; i < positions.count; i += 3) {
        const y =
          (positions.getY(i) + positions.getY(i + 1) + positions.getY(i + 2)) /
            3 -
          0.3;
        const c = Math.floor(y / (b.height / 9)) % 2 === 0 ? red : cream;
        for (let j = 0; j < 3; j++) colours.setXYZ(i + j, c.r, c.g, c.b);
      }
    }
    if (!validation && !buildingRoofOnly) {
      const landmark = santhomeDetails(b);
      if (landmark) root.add(landmark);
    }
  }
  merge(roadCasters, asphalt, root, "road-surfaces");
  const roadSurface = root.getObjectByName("road-surfaces") as
    T.Mesh | undefined;
  if (roadSurface) roadUV(roadSurface.geometry, data.origin);
  // Collision detail must track rebuilt visual LOD, never retain vanished props.
  if (!validation) data.roadDecorCollision = undefined;
  if (!validation && !roofOnly && data.roadCatalogue)
    root.add(
      buildRoadDecor(
        data,
        detail?.center ?? [1000, 1000],
        detail?.radius ?? 360,
      ),
    );
  merge(canopyGeometry, shared.surface, root, "canopies");
  merge(landmarkGeometry, shared.surface, root, "landmark-studies");
  merge(surfaces, validation ? shared.flat : shared.surface, root, "surfaces");
  merge(
    buildings,
    validation ? shared.flat : shared.building,
    root,
    "buildings",
  );
  const roads = lines(
    data.lines.filter((l) => l.kind === "roads").map((l) => l.points),
    1,
    shared.debug,
  );
  roads.name = "road-debug";
  roads.visible = false;
  root.add(roads);
  const footprints = lines(
    data.buildings.flatMap((b) => b.rings),
    0.5,
    shared.debug,
  );
  footprints.name = "footprint-debug";
  footprints.visible = false;
  root.add(footprints);
  const boundary = lines(
    [
      [
        [0, 0],
        [2000, 0],
        [2000, 2000],
        [0, 2000],
        [0, 0],
      ],
    ],
    2,
    shared.bounds,
  );
  boundary.name = "boundary-debug";
  boundary.visible = false;
  root.add(boundary);
  if (!validation) {
    root.add(
      lines(
        data.lines.filter((l) => l.kind === "railways").map((l) => l.points),
        0.35,
        shared.rail,
      ),
    );
    root.add(
      lines(
        data.lines.filter((l) => l.kind === "waterways").map((l) => l.points),
        0.05,
        shared.waterway,
      ),
    );
    if (data.trees.length) {
      const leaves = new T.InstancedMesh(
          treeGeometry,
          shared.tree,
          data.trees.length,
        ),
        trunks = new T.InstancedMesh(
          trunkGeometry,
          shared.trunk,
          data.trees.length,
        ),
        m = new T.Matrix4(),
        q = new T.Quaternion(),
        pos = new T.Vector3(),
        scale = new T.Vector3();
      data.trees.forEach(([x, z], i) => {
        m.compose(pos.set(x, 10, z), q, scale.set(5, 7, 5));
        leaves.setMatrixAt(i, m);
        m.compose(pos.set(x, 4, z), q, scale.set(1, 1, 1));
        trunks.setMatrixAt(i, m);
      });
      leaves.name = "vegetation";
      trunks.name = "vegetation";
      root.add(leaves, trunks);
    }
  }
  if (shadowCasters && !validation)
    root.traverse((o) => {
      if (!(o instanceof T.Mesh)) return;
      o.receiveShadow = true;
      o.castShadow = o.name !== "surfaces";
    });
  if (indexGeometry)
    root.traverse((object) => {
      if (object instanceof T.Mesh && !(object instanceof T.InstancedMesh))
        exactIndex(object.geometry);
    });
  return root;
}
export function disposeSector(root: T.Group) {
  root.traverse((o) => {
    if (o instanceof T.Mesh || o instanceof T.LineSegments) {
      if (o.geometry !== treeGeometry && o.geometry !== trunkGeometry)
        o.geometry.dispose();
      if (o instanceof T.InstancedMesh) o.dispose();
    }
  });
  root.removeFromParent();
}
