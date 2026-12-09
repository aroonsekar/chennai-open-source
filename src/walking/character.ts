import * as T from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import {
  GAIT,
  gaitParameters,
  sampleFoot,
  selectLOD,
  solveLeg,
} from "./motion";
type Limb = { upper: T.Group; lower: T.Group; end: T.Group };
type Rig = {
  body: T.Group;
  head: T.Group;
  arms: Limb[];
  legs: Limb[];
  bag: T.Group;
};
type Ring = [number, number, number, number?];
function loft(rings: Ring[], segments: number) {
  rings = [...rings].sort((a, b) => a[0] - b[0]);
  const p: number[] = [],
    ix: number[] = [];
  for (const [y, rx, rz, shift = 0] of rings)
    for (let i = 0; i < segments; i++) {
      const a = (i / segments) * Math.PI * 2;
      p.push(Math.sin(a) * rx, y, -Math.cos(a) * rz + shift);
    }
  for (let r = 0; r < rings.length - 1; r++)
    for (let i = 0; i < segments; i++) {
      const a = r * segments + i,
        b = r * segments + ((i + 1) % segments),
        c = a + segments,
        d = b + segments;
      ix.push(a, c, b, b, c, d);
    }
  for (const r of [0, rings.length - 1]) {
    const base = p.length / 3;
    p.push(0, rings[r][0], rings[r][3] ?? 0);
    for (let i = 0; i < segments; i++)
      r
        ? ix.push(base, r * segments + ((i + 1) % segments), r * segments + i)
        : ix.push(base, i, (i + 1) % segments);
  }
  const g = new T.BufferGeometry();
  g.setAttribute("position", new T.Float32BufferAttribute(p, 3));
  g.setIndex(ix);
  g.computeVertexNormals();
  return g;
}
function ribbon(points: number[][], width: number, back = false) {
  const p: number[] = [],
    ix: number[] = [];
  points.forEach(([x, y, z], i) => {
    const a = points[Math.max(0, i - 1)],
      b = points[Math.min(points.length - 1, i + 1)],
      dx = b[0] - a[0],
      dy = b[1] - a[1],
      n = Math.hypot(dx, dy) || 1;
    p.push(
      x - ((dy / n) * width) / 2,
      y + ((dx / n) * width) / 2,
      z,
      x + ((dy / n) * width) / 2,
      y - ((dx / n) * width) / 2,
      z,
    );
    if (i) ix.push(i * 2 - 2, i * 2, i * 2 - 1, i * 2 - 1, i * 2, i * 2 + 1);
  });
  if (back)
    for (let i = 0; i < ix.length; i += 3)
      [ix[i], ix[i + 1]] = [ix[i + 1], ix[i]];
  const g = new T.BufferGeometry();
  g.setAttribute("position", new T.Float32BufferAttribute(p, 3));
  g.setIndex(ix);
  g.computeVertexNormals();
  return g;
}
/** Original articulated courier. Reference observations and uncertainty are recorded in study-02. */
export class Courier {
  root = new T.Group();
  shadow: T.Mesh;
  levels: T.Group[] = [];
  lod = 0;
  carrying = false;
  private rigs: Rig[] = [];
  private phase = 0;
  private blend = 0;
  private smoothedSpeed = 0;
  private wasGrounded = true;
  private landing = 0;
  private lastYaw = 0;
  private lean = 0;
  pose = {
    phase: 0,
    speed: 0,
    hipY: GAIT.hip as number,
    feet: [
      { y: GAIT.ankle as number, z: 0, planted: true },
      { y: GAIT.ankle as number, z: 0, planted: true },
    ],
    knees: [0, 0],
    elbows: [0, 0],
    reachErrors: [0, 0],
  };
  constructor(scene: T.Scene) {
    const colors = {
      skin: "#e1c9c5",
      hair: "#28353b",
      cream: "#f1c348",
      teal: "#f1c348",
      shorts: "#263236",
      yellow: "#efb632",
      sole: "#374346",
      ink: "#23363d",
    };
    const mats = new Map<string, T.MeshToonMaterial>(),
      outline = new T.MeshBasicMaterial({
        color: colors.ink,
        side: T.BackSide,
      });
    const mat = (c: string) => {
      if (!mats.has(c))
        mats.set(c, new T.MeshToonMaterial({ color: c, side: T.DoubleSide }));
      return mats.get(c)!;
    };
    for (let level = 0; level < 3; level++) {
      const seg = level === 0 ? 16 : level === 1 ? 10 : 6,
        group = new T.Group(),
        body = new T.Group();
      body.position.y = GAIT.hip;
      group.add(body);
      this.root.add(group);
      this.levels.push(group);
      const sphere = new T.SphereGeometry(1, seg, level === 0 ? 10 : 6),
        box = new RoundedBoxGeometry(1, 1, 1, level === 0 ? 2 : 1, 0.15);
      const add = (
        parent: T.Group,
        geometry: T.BufferGeometry,
        c: string,
        x = 0,
        y = 0,
        z = 0,
        sx = 1,
        sy = 1,
        sz = 1,
        ink = true,
      ) => {
        const m = new T.Mesh(geometry, mat(c));
        m.position.set(x, y, z);
        m.scale.set(sx, sy, sz);
        parent.add(m);
        if (level < 2 && ink) {
          const b = new T.Mesh(geometry, outline);
          b.scale.set(1.018, 1.012, 1.018);
          m.add(b);
        }
        return m;
      };
      const oval = (
        p: T.Group,
        c: string,
        x: number,
        y: number,
        z: number,
        sx: number,
        sy: number,
        sz: number,
      ) => add(p, sphere, c, x, y, z, sx, sy, sz);
      const block = (
        p: T.Group,
        c: string,
        x: number,
        y: number,
        z: number,
        sx: number,
        sy: number,
        sz: number,
      ) => add(p, box, c, x, y, z, sx, sy, sz);
      const torso = loft(
        [
          [-0.095, 0.207, 0.174],
          [0.09, 0.181, 0.134],
          [0.29, 0.2, 0.112],
          [0.405, 0.211, 0.103],
          [0.425, 0.076, 0.067],
        ],
        seg,
      ).toNonIndexed();
      const tp = torso.getAttribute("position"),
        paint = new Float32Array(tp.count * 3),
        cc = new T.Color(colors.cream),
        tc = new T.Color(colors.teal);
      for (let i = 0; i < tp.count; i++) {
        const c = tp.getZ(i) < -0.03 ? cc : tc;
        paint[i * 3] = c.r;
        paint[i * 3 + 1] = c.g;
        paint[i * 3 + 2] = c.b;
      }
      torso.setAttribute("color", new T.BufferAttribute(paint, 3));
      const shirt = add(body, torso, "#ffffff");
      (shirt.material as T.MeshToonMaterial).vertexColors = true;
      add(
        body,
        loft(
          [
            [-0.055, 0.16, 0.1],
            [0.035, 0.151, 0.096],
          ],
          seg,
        ),
        colors.shorts,
      );
      add(
        body,
        loft(
          [
            [0.405, 0.049, 0.05],
            [0.485, 0.047, 0.05],
          ],
          seg,
        ),
        colors.skin,
      );
      // Head dimensions: crown 1.72 m, pointed jaw and narrower cheeks instead of a sphere.
      const head = new T.Group();
      head.position.y = 0.455;
      head.scale.set(1.22, 1.074, 1.14);
      body.add(head);
      add(
        head,
        loft(
          [
            [0, 0.038, 0.062, -0.012],
            [0.035, 0.075, 0.088, -0.009],
            [0.09, 0.112, 0.111],
            [0.16, 0.122, 0.116],
            [0.245, 0.114, 0.108],
            [0.29, 0.07, 0.075],
          ],
          seg,
        ),
        colors.skin,
      );
      for (const side of [-1, 1])
        oval(head, colors.skin, side * 0.12, 0.145, 0.012, 0.026, 0.043, 0.022);
      // Uneven fringe, sideburns and nape; no cap-shaped horizontal slab.
      const hp: number[] = [],
        hi: number[] = [];
      for (let r = 0; r < 5; r++)
        for (let i = 0; i < seg; i++) {
          const a = (i / seg) * Math.PI * 2,
            front = Math.cos(a),
            bottom = 0.075 + 0.115 * Math.max(0, front),
            ry = [bottom, 0.25, 0.31, 0.335, 0.34][r],
            rx = [0.127, 0.132, 0.106, 0.058, 0.003][r],
            rz = [0.121, 0.129, 0.109, 0.065, 0.003][r];
          hp.push(Math.sin(a) * rx, ry, -Math.cos(a) * rz + 0.012);
        }
      for (let r = 0; r < 4; r++)
        for (let i = 0; i < seg; i++) {
          const a = r * seg + i,
            b = r * seg + ((i + 1) % seg);
          hi.push(a, a + seg, b, b, a + seg, b + seg);
        }
      const hair = new T.BufferGeometry();
      hair.setAttribute("position", new T.Float32BufferAttribute(hp, 3));
      hair.setIndex(hi);
      hair.computeVertexNormals();
      add(head, hair, colors.hair);
      if (level < 2) {
        for (let i = 0; i < 4; i++) {
          const g = new T.ConeGeometry(
            0.038 + i * 0.004,
            0.085 + (i % 2) * 0.018,
            4,
          );
          const bang = add(
            head,
            g,
            colors.hair,
            -0.09 + i * 0.055,
            0.218 + i * 0.007,
            -0.108,
          );
          bang.rotation.z = Math.PI - 0.55;
          bang.rotation.x = 0.17;
        }
        const tuft = add(
          head,
          new T.ConeGeometry(0.047, 0.1, 5),
          colors.hair,
          0.024,
          0.068,
          0.118,
        );
        tuft.rotation.x = Math.PI * 0.72;
        for (const side of [-1, 1]) {
          oval(
            head,
            "#f0ebe2",
            side * 0.054,
            0.153,
            -0.105,
            0.034,
            0.018,
            0.014,
          );
          oval(
            head,
            colors.ink,
            side * 0.052,
            0.152,
            -0.119,
            0.013,
            0.017,
            0.006,
          );
          if (level === 0) {
            oval(
              head,
              "#e9eadf",
              side * 0.049,
              0.157,
              -0.124,
              0.003,
              0.003,
              0.002,
            );
            const brow = block(
              head,
              colors.hair,
              side * 0.057,
              0.181,
              -0.109,
              0.064,
              0.009,
              0.009,
            );
            brow.rotation.z = side * 0.1;
          }
          const lid = block(
            head,
            colors.ink,
            side * 0.054,
            0.163,
            -0.118,
            0.063,
            0.005,
            0.007,
          );
          lid.rotation.z = side * 0.04;
        }
        add(
          head,
          loft(
            [
              [0.108, 0.005, 0.006, -0.117],
              [0.12, 0.014, 0.012, -0.122],
              [0.155, 0.005, 0.006, -0.11],
            ],
            6,
          ),
          colors.skin,
        );
        block(head, "#926e69", 0, 0.073, -0.112, 0.032, 0.004, 0.005);
      }
      // The user's chosen wardrobe: soft dark sling bag high on the back.
      const bag = new T.Group();
      bag.position.set(0.025, 0.16, 0.155);
      body.add(bag);
      oval(bag, "#555450", 0, 0, 0, 0.145, 0.2, 0.067);
      add(bag, sphere, "#605d57", 0, -0.012, 0.044, 0.122, 0.16, 0.029, false);
      if (level === 0) {
        const seam = block(
          bag,
          "#343b3a",
          0.068,
          0.04,
          0.068,
          0.006,
          0.19,
          0.004,
        );
        seam.rotation.z = -0.3;
        block(bag, "#a2a299", 0.043, 0.128, 0.074, 0.012, 0.021, 0.006);
        block(body, "#677c77", -0.095, 0.28, -0.114, 0.042, 0.022, 0.006);
        block(body, "#dce3d4", -0.095, 0.284, -0.119, 0.023, 0.006, 0.003);
      }
      for (const z of [-0.126, 0.118])
        add(
          body,
          ribbon(
            [
              [0.16, 0.402, z],
              [0.072, 0.23, z + Math.sign(z) * 0.01],
              [-0.08, 0.13, z],
              [-0.19, 0.09, z],
            ],
            0.044,
            z > 0,
          ),
          "#5a5751",
          0,
          0,
          0,
          1,
          1,
          1,
          false,
        );
      const arms: Limb[] = [],
        legs: Limb[] = [];
      for (const side of [-1, 1]) {
        const upper = new T.Group(),
          lower = new T.Group(),
          hand = new T.Group();
        upper.position.set(side * 0.223, 0.405, 0);
        lower.position.y = -0.235;
        hand.position.y = -0.23;
        body.add(upper);
        upper.add(lower);
        lower.add(hand);
        arms.push({ upper, lower, end: hand });
        add(
          upper,
          loft(
            [
              [0.018, 0.038, 0.043],
              [-0.045, 0.074, 0.067],
              [-0.17, 0.07, 0.064],
            ],
            seg,
          ),
          colors.cream,
        );
        add(
          upper,
          loft(
            [
              [-0.13, 0.047, 0.046],
              [-0.235, 0.038, 0.038],
            ],
            seg,
          ),
          colors.skin,
        );
        add(
          lower,
          loft(
            [
              [0, 0.039, 0.039],
              [-0.09, 0.037, 0.036],
              [-0.23, 0.028, 0.026],
            ],
            seg,
          ),
          colors.skin,
        );
        oval(hand, colors.skin, 0, -0.047, -0.003, 0.034, 0.065, 0.025);
        if (level === 0)
          oval(
            hand,
            colors.skin,
            side * -0.032,
            -0.03,
            -0.015,
            0.014,
            0.031,
            0.015,
          );
        const thigh = new T.Group(),
          shin = new T.Group(),
          foot = new T.Group();
        thigh.position.set(side * 0.086, GAIT.hip, 0);
        shin.position.y = -GAIT.thigh;
        foot.position.y = -GAIT.shin;
        group.add(thigh);
        thigh.add(shin);
        shin.add(foot);
        legs.push({ upper: thigh, lower: shin, end: foot });
        add(
          thigh,
          loft(
            [
              [0.015, 0.104, 0.112],
              [-0.18, 0.112, 0.108],
              [-0.37, 0.096, 0.095],
            ],
            seg,
          ),
          colors.shorts,
        );
        add(shin, sphere, colors.shorts, 0, 0, 0, 0.093, 0.073, 0.093, false);
        add(
          shin,
          loft(
            [
              [0.018, 0.094, 0.094],
              [-0.1, 0.091, 0.087],
              [-0.2, 0.096, 0.087],
              [-0.26, 0.069, 0.067],
              [-0.29, 0.063, 0.061],
              [-0.32, 0.061, 0.059],
            ],
            seg,
          ),
          colors.shorts,
        );
        add(
          shin,
          loft(
            [
              [-0.31, 0.039, 0.039],
              [-0.37, 0.033, 0.035],
            ],
            seg,
          ),
          colors.skin,
        );
        add(
          shin,
          loft(
            [
              [-0.355, 0.039, 0.04],
              [-0.42, 0.038, 0.039],
            ],
            seg,
          ),
          colors.sole,
        );
        block(foot, colors.sole, 0, -0.105, -0.046, 0.126, 0.03, 0.249);
        block(foot, colors.yellow, 0, -0.051, -0.052, 0.122, 0.09, 0.235);
        add(
          foot,
          loft(
            [
              [-0.025, 0.056, 0.055],
              [0.056, 0.054, 0.051],
            ],
            seg,
          ),
          colors.yellow,
        );
        if (level === 0) {
          block(foot, "#d09223", 0, 0.0, -0.049, 0.06, 0.024, 0.1);
          for (const z of [-0.06, -0.12])
            block(foot, colors.ink, 0, -0.004, z, 0.123, 0.009, 0.028);
          block(foot, colors.ink, 0, 0.018, -0.056, 0.07, 0.054, 0.009);
          block(
            foot,
            colors.ink,
            side * 0.061,
            -0.045,
            -0.02,
            0.006,
            0.013,
            0.095,
          );
        }
      }
      // Keep per-joint articulation but batch its rigid coloured components.
      const joints = [
        body,
        head,
        bag,
        ...arms.flatMap((l) => [l.upper, l.lower, l.end]),
        ...legs.flatMap((l) => [l.upper, l.lower, l.end]),
      ];
      for (const joint of joints) {
        const fills: T.BufferGeometry[] = [],
          borders: T.BufferGeometry[] = [];
        for (const piece of [...joint.children]) {
          if (!(piece instanceof T.Mesh)) continue;
          piece.updateMatrix();
          const g = (
            piece.geometry.index
              ? piece.geometry.toNonIndexed()
              : piece.geometry.clone()
          ).applyMatrix4(piece.matrix);
          g.deleteAttribute("uv");
          if (!g.hasAttribute("color")) {
            const c = (piece.material as T.MeshToonMaterial).color,
              a = new Float32Array(g.getAttribute("position").count * 3);
            for (let i = 0; i < a.length; i += 3) {
              a[i] = c.r;
              a[i + 1] = c.g;
              a[i + 2] = c.b;
            }
            g.setAttribute("color", new T.BufferAttribute(a, 3));
          }
          fills.push(g);
          for (const border of piece.children)
            if (border instanceof T.Mesh) {
              border.updateMatrix();
              const bg = (
                border.geometry.index
                  ? border.geometry.toNonIndexed()
                  : border.geometry.clone()
              )
                .applyMatrix4(border.matrix)
                .applyMatrix4(piece.matrix);
              bg.deleteAttribute("color");
              bg.deleteAttribute("uv");
              borders.push(bg);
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
        for (const g of [...fills, ...borders]) g.dispose();
      }
      this.rigs.push({ body, head, arms, legs, bag });
    }
    scene.add(this.root);
    this.shadow = new T.Mesh(
      new T.CircleGeometry(0.29, 24),
      new T.MeshBasicMaterial({
        color: "#324849",
        transparent: true,
        opacity: 0.2,
        depthWrite: false,
      }),
    );
    this.shadow.rotation.x = -Math.PI / 2;
    scene.add(this.shadow);
  }
  sampleFeet() {
    this.root.updateMatrixWorld(true);
    return this.rigs[this.lod].legs.map((l) =>
      l.end.localToWorld(new T.Vector3(0, -0.12, 0)).toArray(),
    );
  }
  /** Deterministic pose sampling for the isolated review fixture; does not move the player. */
  reviewPose(time: number, speed: number, grounded = true, vy = 0) {
    this.smoothedSpeed = speed;
    this.blend = speed > 0.01 ? 1 : 0;
    this.phase = ((time * speed) / gaitParameters(speed).stride) % 1;
    this.landing = 0;
    this.lean = 0;
    this.wasGrounded = grounded;
    this.update(0, speed, grounded, vy, 5, time);
  }
  update(
    dt: number,
    speed: number,
    grounded: boolean,
    vy: number,
    distance: number,
    time: number,
    travel?: number,
  ) {
    dt = Math.min(0.2, Math.max(0, dt));
    this.lod = selectLOD(this.lod, distance);
    this.levels.forEach((g, i) => (g.visible = i === this.lod));
    this.smoothedSpeed +=
      (speed - this.smoothedSpeed) * (1 - Math.exp(-14 * dt));
    const moving = Math.min(1, this.smoothedSpeed / 0.65);
    this.blend += (moving - this.blend) * (1 - Math.exp(-16 * dt));
    const params = gaitParameters(this.smoothedSpeed);
    this.phase = (this.phase + (travel ?? speed * dt) / params.stride) % 1;
    if (grounded && !this.wasGrounded) this.landing = 0.045;
    this.landing *= Math.exp(-18 * dt);
    this.wasGrounded = grounded;
    const turn = Math.atan2(
      Math.sin(this.root.rotation.y - this.lastYaw),
      Math.cos(this.root.rotation.y - this.lastYaw),
    );
    this.lastYaw = this.root.rotation.y;
    this.lean +=
      (Math.max(-0.12, Math.min(0.12, turn * 2)) - this.lean) *
      (1 - Math.exp(-8 * dt));
    const rig = this.rigs[this.lod],
      hipY =
        GAIT.hip +
        (grounded
          ? (Math.cos(this.phase * Math.PI * 4) * 0.012 -
              0.05 -
              params.run * 0.025) *
              this.blend -
            this.landing
          : 0);
    rig.body.position.y = hipY;
    rig.body.rotation.x = grounded
      ? -0.025 - this.blend * (0.035 + params.run * 0.055)
      : -0.08;
    rig.body.rotation.z = -this.lean;
    rig.body.rotation.y =
      Math.sin(this.phase * Math.PI * 2) * 0.035 * this.blend;
    rig.head.rotation.y = -rig.body.rotation.y * 0.7;
    rig.head.rotation.x = -rig.body.rotation.x * 0.5;
    rig.bag.rotation.x =
      Math.sin(this.phase * Math.PI * 2 + 0.6) * 0.07 * this.blend;
    rig.bag.rotation.z =
      0.02 + Math.sin(this.phase * Math.PI * 2) * 0.025 * this.blend;
    this.pose = {
      phase: this.phase,
      speed,
      hipY,
      feet: [],
      knees: [],
      elbows: [],
      reachErrors: [],
    };
    rig.legs.forEach((l, i) => {
      const f = sampleFoot(this.phase + i * 0.5, speed);
      let y = GAIT.ankle + (f.y - GAIT.ankle) * this.blend,
        z = f.z * this.blend;
      if (!grounded) {
        y += i === 0 ? 0.16 : 0.07;
        z = i === 0 ? -0.18 : 0.13;
      }
      const a = solveLeg(hipY, y, z);
      l.upper.position.y = hipY;
      l.upper.rotation.x = a.hip;
      l.lower.rotation.x = a.knee;
      l.end.rotation.x =
        a.ankle + (grounded ? f.roll * this.blend : Math.min(0.3, -vy * 0.04));
      this.pose.feet.push({ y, z, planted: grounded && f.planted });
      this.pose.knees.push(a.knee);
      this.pose.reachErrors.push(a.reachError);
    });
    rig.arms.forEach((l, i) => {
      const swing = Math.sin((this.phase + i * 0.5) * Math.PI * 2);
      l.upper.rotation.x = grounded
        ? swing * (0.24 + params.run * 0.35) * this.blend
        : i === 0
          ? 0.4
          : -0.15;
      l.upper.rotation.z =
        (i ? 1 : -1) * (grounded ? 0.14 + Math.abs(this.lean) * 0.2 : 0.35);
      l.lower.rotation.x = grounded
        ? 0.12 + params.run * 0.65 + Math.max(0, swing) * 0.16 * this.blend
        : 1.1;
      l.end.rotation.x = -0.06;
      this.pose.elbows.push(l.lower.rotation.x);
    });
    if (this.blend < 0.03 && grounded)
      rig.body.position.y += Math.sin(time * 1.7) * 0.003;
  }
}
