import * as T from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
/** Original metre-scale courier, procedurally built; no reference-game assets. */
export class Courier {
  root = new T.Group();
  shadow: T.Mesh;
  lod = 0;
  levels: T.Group[] = [];
  carrying = false;
  private rigs: {
    body: T.Group;
    arms: T.Group[];
    legs: T.Group[];
    bag: T.Mesh;
  }[] = [];
  private phase = 0;
  constructor(scene: T.Scene) {
    const cube = new RoundedBoxGeometry(1, 1, 1, 1, 0.16),
      round = new T.SphereGeometry(1, 8, 6),
      outline = new T.MeshBasicMaterial({ color: "#253a39", side: T.BackSide }),
      materials = new Map<string, T.MeshToonMaterial>();
    const material = (color: string) => {
      if (!materials.has(color))
        materials.set(color, new T.MeshToonMaterial({ color }));
      return materials.get(color)!;
    };
    for (let level = 0; level < 3; level++) {
      const g = new T.Group(),
        body = new T.Group();
      g.add(body);
      this.root.add(g);
      this.levels.push(g);
      const part = (
        parent: T.Group,
        color: string,
        x: number,
        y: number,
        z: number,
        sx: number,
        sy: number,
        sz: number,
        rounded = false,
      ) => {
        const mesh = new T.Mesh(rounded ? round : cube, material(color));
        mesh.position.set(x, y, z);
        mesh.scale.set(sx, sy, sz);
        parent.add(mesh);
        if (level === 0) {
          const border = new T.Mesh(mesh.geometry, outline);
          border.scale.set(1.045, 1.035, 1.045);
          mesh.add(border);
        }
        return mesh;
      };
      part(body, "#32868a", 0, 1.03, 0, 0.48, 0.52, 0.31); // teal courier shirt
      part(body, "#cd8c60", 0, 1.43, -0.015, 0.245, 0.245, 0.22, true);
      part(body, "#243b43", 0, 1.49, 0.045, 0.25, 0.22, 0.23, true); // dark rounded hair silhouette
      part(body, "#243b43", 0, 1.59, -0.12, 0.22, 0.085, 0.13, true);
      const bag = part(body, "#e4ab35", 0.33, 0.82, 0.08, 0.24, 0.4, 0.4);
      if (level === 0) {
        part(body, "#f2ce65", 0.46, 0.92, 0.08, 0.015, 0.06, 0.27);
        const strap = part(
          body,
          "#e4ab35",
          0.02,
          1.08,
          -0.174,
          0.065,
          0.66,
          0.035,
        );
        strap.rotation.z = 0.62;
        part(body, "#f6d978", 0.16, 1.15, -0.17, 0.11, 0.075, 0.03);
        for (const x of [-0.085, 0.085])
          part(body, "#243a34", x, 1.45, -0.218, 0.035, 0.045, 0.018);
        part(body, "#edb184", 0, 1.39, -0.245, 0.065, 0.065, 0.055);
      }
      const arms: T.Group[] = [],
        legs: T.Group[] = [];
      if (level < 2)
        for (const side of [-1, 1]) {
          const arm = new T.Group();
          arm.position.set(side * 0.32, 1.2, 0);
          body.add(arm);
          arms.push(arm);
          part(arm, "#efe8cb", 0, -0.12, 0, 0.19, 0.27, 0.2);
          part(arm, "#cd8c60", 0, -0.32, 0, 0.14, 0.23, 0.15);
          const leg = new T.Group();
          leg.position.set(side * 0.135, 0.81, 0);
          body.add(leg);
          legs.push(leg);
          part(leg, "#273637", 0, -0.18, 0, 0.24, 0.36, 0.28);
          part(leg, "#cd8c60", 0, -0.49, 0, 0.145, 0.28, 0.16);
          part(leg, "#e4ab35", 0, -0.71, -0.07, 0.25, 0.17, 0.37);
        }
      else {
        part(body, "#273637", 0, 0.45, 0, 0.4, 0.72, 0.26);
        part(body, "#e4ab35", 0, 0.09, -0.05, 0.44, 0.16, 0.35);
      }
      // Batch rigid pieces per animated joint; preserve the separately tinted bag.
      for (const joint of [body, ...arms, ...legs]) {
        const pieces = joint.children.filter(
          (o): o is T.Mesh => o instanceof T.Mesh && o !== bag,
        );
        const fills: T.BufferGeometry[] = [],
          borders: T.BufferGeometry[] = [];
        for (const piece of pieces) {
          piece.updateMatrix();
          const geometry = (
            piece.geometry.index
              ? piece.geometry.toNonIndexed()
              : piece.geometry.clone()
          ).applyMatrix4(piece.matrix);
          const c = (piece.material as T.MeshToonMaterial).color;
          const colors = new Float32Array(
            geometry.getAttribute("position").count * 3,
          );
          for (let i = 0; i < colors.length; i += 3) {
            colors[i] = c.r;
            colors[i + 1] = c.g;
            colors[i + 2] = c.b;
          }
          geometry.setAttribute("color", new T.BufferAttribute(colors, 3));
          fills.push(geometry);
          for (const child of piece.children)
            if (child instanceof T.Mesh) {
              child.updateMatrix();
              borders.push(
                (child.geometry.index
                  ? child.geometry.toNonIndexed()
                  : child.geometry.clone()
                )
                  .applyMatrix4(child.matrix)
                  .applyMatrix4(piece.matrix),
              );
            }
          joint.remove(piece);
        }
        if (fills.length)
          joint.add(
            new T.Mesh(
              mergeGeometries(fills),
              new T.MeshToonMaterial({ vertexColors: true }),
            ),
          );
        if (borders.length)
          joint.add(new T.Mesh(mergeGeometries(borders), outline));
        for (const geometry of [...fills, ...borders]) geometry.dispose();
      }
      this.rigs.push({ body, arms, legs, bag });
    }
    scene.add(this.root);
    this.shadow = new T.Mesh(
      new T.CircleGeometry(0.43, 20),
      new T.MeshBasicMaterial({
        color: "#314b42",
        transparent: true,
        opacity: 0.2,
        depthWrite: false,
      }),
    );
    this.shadow.rotation.x = -Math.PI / 2;
    scene.add(this.shadow);
  }
  reviewPose(time: number, speed: number, grounded = true, vy = 0) {
    this.phase = time * speed * 5.6;
    this.update(0, speed, grounded, vy, 5, time);
  }
  update(
    dt: number,
    speed: number,
    grounded: boolean,
    vy: number,
    distance: number,
    time: number,
  ) {
    this.lod = distance < 13 ? 0 : distance < 28 ? 1 : 2;
    this.levels.forEach((g, i) => (g.visible = i === this.lod));
    const rig = this.rigs[this.lod],
      motion = Math.min(1, speed / 2.8);
    this.phase += speed * dt * 5.6;
    rig.body.position.y = grounded
      ? Math.abs(Math.sin(this.phase)) * motion * 0.035
      : 0;
    rig.body.rotation.x = grounded ? -Math.min(0.1, speed * 0.015) : -0.08;
    rig.body.rotation.z = grounded ? Math.sin(this.phase) * motion * 0.025 : 0;
    rig.arms.forEach((a, i) => {
      a.rotation.x = grounded
        ? Math.sin(this.phase + i * Math.PI) * motion * 0.65
        : -0.9;
      a.rotation.z = (i ? 1 : -1) * (grounded ? 0.08 : 0.35);
    });
    rig.legs.forEach(
      (l, i) =>
        (l.rotation.x = grounded
          ? -Math.sin(this.phase + i * Math.PI) * motion * 0.65
          : (i ? 0.25 : -0.3) + Math.min(0.15, vy * 0.02)),
    );
    rig.bag.material instanceof T.MeshToonMaterial &&
      rig.bag.material.color.set(this.carrying ? "#f6c34d" : "#e4ab35");
    if (speed < 0.1 && grounded)
      rig.body.position.y = Math.sin(time * 2) * 0.008;
  }
}
