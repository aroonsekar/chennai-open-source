import * as T from "three";
/** Original procedural auto and passenger, reused at metre scale. */
export function createActors(scene: T.Scene) {
  const boxGeo = new T.BoxGeometry(1, 1, 1),
    sphereGeo = new T.SphereGeometry(1, 10, 8),
    cylGeo = new T.CylinderGeometry(1, 1, 1, 10);
  const mats = new Map<string, T.MeshStandardMaterial>();
  function mat(c: string) {
    if (!mats.has(c))
      mats.set(c, new T.MeshStandardMaterial({ color: c, roughness: 0.85 }));
    return mats.get(c)!;
  }
  function mesh(
    g: T.BufferGeometry,
    c: string,
    x: number,
    y: number,
    z: number,
    sx: number,
    sy: number,
    sz: number,
    parent: T.Object3D = scene,
  ) {
    const m = new T.Mesh(g, mat(c));
    m.position.set(x, y, z);
    m.scale.set(sx, sy, sz);
    m.castShadow = sy > 1;
    m.receiveShadow = true;
    parent.add(m);
    return m;
  }
  function box(
    c: string,
    x: number,
    y: number,
    z: number,
    sx: number,
    sy: number,
    sz: number,
    p: T.Object3D = scene,
  ) {
    return mesh(boxGeo, c, x, y, z, sx, sy, sz, p);
  }
  function human(parent: T.Object3D, x: number, z: number, color: string) {
    const g = new T.Group();
    g.position.set(x, 0, z);
    parent.add(g);
    mesh(cylGeo, color, 0, 1.25, 0, 0.33, 0.9, 0.28, g);
    mesh(sphereGeo, "#ad7756", 0, 1.95, 0, 0.28, 0.3, 0.28, g);
    for (const a of [-0.18, 0.18])
      box("#3d5052", a, 0.45, 0, 0.17, 0.9, 0.2, g);
    return g;
  }
  const passenger = human(scene, 2, 0, "#d97d69");
  const auto = new T.Group();
  scene.add(auto);
  box("#205d49", 0, 0.7, 0, 1.9, 0.65, 3.1, auto);
  box("#f0bd35", 0, 1.1, -0.85, 1.95, 0.6, 1.3, auto);
  box("#28624c", 0, 1, -1.52, 1.6, 0.8, 0.18, auto);
  box("#efc13b", 0, 1.5, 1.1, 1.9, 0.65, 0.6, auto);
  box("#272f2b", 0, 2.4, 0.4, 2.05, 0.22, 2.65, auto);
  for (const x of [-0.9, 0.9])
    for (const z of [-0.8, 1.3])
      box("#e8ba39", x, 1.9, z, 0.09, 0.9, 0.09, auto);
  const glass = new T.Mesh(
    new T.BoxGeometry(1.65, 0.7, 0.05),
    new T.MeshStandardMaterial({
      color: "#aedbda",
      transparent: true,
      opacity: 0.6,
    }),
  );
  glass.position.set(0, 1.9, -0.85);
  auto.add(glass);
  box("#81543a", 0, 1.18, 0.85, 1.5, 0.22, 0.7, auto);
  box("#81543a", 0, 1.5, 1.15, 1.5, 0.6, 0.18, auto);
  box("#4c4435", 0, 1.15, -0.35, 0.7, 0.2, 0.5, auto);
  box("#303a33", 0, 1.55, -0.6, 0.7, 0.07, 0.1, auto);
  for (const [x, z] of [
    [0, -1.12],
    [-0.95, 1],
    [0.95, 1],
  ]) {
    const w = mesh(cylGeo, "#26332e", x, 0.45, z, 0.43, 0.24, 0.43, auto);
    w.rotation.z = Math.PI / 2;
    const hub = mesh(cylGeo, "#b6b8a0", x, 0.45, z, 0.2, 0.26, 0.2, auto);
    hub.rotation.z = Math.PI / 2;
  }
  for (const x of [-0.63, 0.63])
    box("#fff0bd", x, 1.15, -1.63, 0.35, 0.28, 0.08, auto);
  for (const x of [-1.12, 1.12]) {
    box("#2f423d", x, 1.8, -0.8, 0.35, 0.1, 0.1, auto);
    box("#b6d7d0", x * 1.12, 1.9, -0.8, 0.2, 0.28, 0.12, auto);
  }
  human(auto, 0, -0.3, "#e8dcc2").scale.setScalar(0.72);
  const onboard = human(auto, 0, 0.7, "#d97d69");
  onboard.scale.setScalar(0.68);
  onboard.position.y = 0.65;
  onboard.visible = false;
  const marker = new T.Group();
  scene.add(marker);
  const ring = new T.Mesh(new T.TorusGeometry(3, 0.12, 6, 40), mat("#f1b440"));
  ring.rotation.x = Math.PI / 2;
  marker.add(ring);
  const beam = mesh(cylGeo, "#f7ca5a", 0, 3, 0, 0.15, 5, 0.15, marker);
  beam.castShadow = false;
  const arrow = new T.Group();
  auto.add(arrow);
  arrow.position.y = 3.7;
  const head = new T.Mesh(new T.ConeGeometry(0.35, 0.8, 3), mat("#fff2b2"));
  head.rotation.x = -Math.PI / 2;
  head.position.z = -0.5;
  arrow.add(head);
  box("#fff2b2", 0, 0, 0.1, 0.12, 0.1, 0.7, arrow);

  return { auto, passenger, onboard, marker, arrow, beam };
}
