import * as T from "three";
export type Quality = "low" | "medium" | "high";
export function snapShadowCoordinate(value: number, texel: number) {
  return Math.round(value / texel) * texel;
}
/** One cached, geographically anchored sun shadow. No geometry is displaced. */
export class WorldLighting {
  readonly sun = new T.DirectionalLight("#fff1dd", 2.2);
  private readonly haze = new T.Fog("#c9dcd7", 2500, 9000);
  private quality: Quality = "low";
  private dirty = true;
  private lastX = Infinity;
  private lastZ = Infinity;
  private lastSpan = 0;
  private lastRevision = -1;
  private lastAnchorX = Infinity;
  private lastAnchorY = Infinity;
  private updates = 0;
  constructor(
    private scene: T.Scene,
    private renderer: T.WebGLRenderer,
  ) {
    scene.add(new T.HemisphereLight("#eff8f5", "#8f9b85", 1.3));
    this.sun.position.set(-900, 1800, 700);
    this.sun.castShadow = true;
    this.sun.shadow.bias = -0.00012;
    this.sun.shadow.normalBias = 0.15;
    this.sun.shadow.intensity = 0.65;
    this.sun.shadow.camera.near = 1;
    this.sun.shadow.camera.far = 4200;
    scene.add(this.sun, this.sun.target);
    renderer.toneMapping = T.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.05;
    renderer.shadowMap.type = T.BasicShadowMap;
    renderer.shadowMap.autoUpdate = false;
    // Include shadow passes in measured draw/triangle counts.
    renderer.info.autoReset = false;
  }
  setQuality(value: string) {
    const quality = value === "high" || value === "medium" ? value : "low";
    if (quality !== this.quality) {
      this.quality = quality;
      this.renderer.shadowMap.type =
        quality === "high" ? T.PCFSoftShadowMap : T.BasicShadowMap;
      this.invalidateMaterials();
      this.releaseShadow();
      this.dirty = true;
    }
  }
  private invalidateMaterials() {
    this.scene.traverse((object) => {
      if (!(object instanceof T.Mesh)) return;
      const materials = Array.isArray(object.material)
        ? object.material
        : [object.material];
      for (const material of materials) material.needsUpdate = true;
    });
  }
  private releaseShadow() {
    this.sun.shadow.map?.dispose();
    this.sun.shadow.map = null;
    this.sun.shadow.mapPass?.dispose();
    this.sun.shadow.mapPass = null;
  }
  prepare(
    target: T.Vector3,
    anchor: number[],
    distance: number,
    revision: number,
    validation: boolean,
  ) {
    this.scene.fog = validation ? null : this.haze;
    const enabled = !validation && this.quality !== "low";
    if (this.renderer.shadowMap.enabled !== enabled) {
      this.renderer.shadowMap.enabled = enabled;
      // Three does not invalidate already compiled material programs when only
      // renderer.shadowMap.enabled changes. Low -> Medium must rebuild them.
      this.invalidateMaterials();
      this.dirty = true;
      if (!enabled) this.releaseShadow();
    }
    if (!enabled) return;
    const resolution = this.quality === "high" ? 2048 : 1024;
    const span =
      Math.round(Math.max(150, Math.min(1200, distance * 0.6)) / 50) * 50;
    const texel = (2 * span) / resolution;
    const x = snapShadowCoordinate(anchor[0] + target.x, texel) - anchor[0];
    const z = anchor[1] - snapShadowCoordinate(anchor[1] - target.z, texel);
    if (
      !this.dirty &&
      x === this.lastX &&
      z === this.lastZ &&
      span === this.lastSpan &&
      revision === this.lastRevision &&
      anchor[0] === this.lastAnchorX &&
      anchor[1] === this.lastAnchorY
    )
      return;
    this.lastX = x;
    this.lastZ = z;
    this.lastSpan = span;
    this.lastRevision = revision;
    this.lastAnchorX = anchor[0];
    this.lastAnchorY = anchor[1];
    this.sun.position.set(x - 900, 1800, z + 700);
    this.sun.target.position.set(x, 0, z);
    const camera = this.sun.shadow.camera;
    camera.left = -span;
    camera.right = span;
    camera.top = span;
    camera.bottom = -span;
    camera.updateProjectionMatrix();
    this.sun.shadow.mapSize.set(resolution, resolution);
    this.renderer.shadowMap.needsUpdate = true;
    this.dirty = false;
    this.updates++;
  }
  stats() {
    return {
      quality: this.quality,
      shadows: this.renderer.shadowMap.enabled,
      shadowResolution: this.renderer.shadowMap.enabled
        ? this.sun.shadow.mapSize.x
        : 0,
      shadowUpdates: this.updates,
      shadowFilter: this.quality === "high" ? "PCF soft" : "single sample",
      shadowHalfSpan: this.lastSpan,
      toneMapping: "ACES Filmic",
      exposure: 1.05,
      countsIncludeShadowPass: true,
    };
  }
}
