/** Metres and seconds. Local character physics, independent of rendering and input. */
export interface WalkGround {
  floor(x: number, z: number, feet: number): number | null;
  blocked(
    x: number,
    z: number,
    feet: number,
    radius: number,
    height: number,
  ): boolean;
}
export interface WalkControls {
  x: number;
  z: number;
  sprint: boolean;
  jump: boolean;
}
export const BODY = {
  height: 1.72,
  radius: 0.29,
  step: 0.42,
  walk: 2.8,
  sprint: 5.2,
  gravity: 22,
  jump: 6.1,
} as const;
export const FIXED_STEP = 1 / 120;
export const MAX_CATCHUP = 0.2;
export class Walker {
  simulationTime = 0;
  private accumulator = 0;
  x: number;
  z: number;
  y: number;
  yaw = 0;
  vx = 0;
  vz = 0;
  vy = 0;
  grounded = true;
  distance = 0;
  collisions = 0;
  jumps = 0;
  private jumpHeld = false;
  private coyote = 0.1;
  private jumpBuffer = 0;
  constructor(x: number, z: number, y = 0.12) {
    this.x = x;
    this.z = z;
    this.y = y;
  }
  get speed() {
    return Math.hypot(this.vx, this.vz);
  }
  stop() {
    this.vx = this.vz = 0;
    this.jumpHeld = false;
    this.jumpBuffer = 0;
    this.accumulator = 0;
  }
  step(dt: number, input: WalkControls, ground: WalkGround) {
    if (!Number.isFinite(dt) || dt <= 0) return;
    dt = Math.min(dt, MAX_CATCHUP);
    if (input.jump && !this.jumpHeld) this.jumpBuffer = 0.12;
    this.jumpHeld = input.jump;
    this.accumulator += dt;
    const steps = Math.min(
        24,
        Math.floor((this.accumulator + 1e-10) / FIXED_STEP),
      ),
      h = FIXED_STEP;
    this.accumulator = Math.max(0, this.accumulator - steps * h);
    const length = Math.hypot(input.x, input.z),
      scale = length > 1 ? 1 / length : 1;
    const speed = input.sprint ? BODY.sprint : BODY.walk;
    const targetX = input.x * scale * speed,
      targetZ = input.z * scale * speed;
    for (let i = 0; i < steps; i++) {
      this.simulationTime += h;
      this.coyote = this.grounded ? 0.1 : Math.max(0, this.coyote - h);
      this.jumpBuffer = Math.max(0, this.jumpBuffer - h);
      if (this.jumpBuffer > 0 && this.coyote > 0) {
        this.vy = BODY.jump;
        this.grounded = false;
        this.coyote = 0;
        this.jumpBuffer = 0;
        this.jumps++;
      }
      const blend = 1 - Math.exp(-(this.grounded ? 18 : 7) * h);
      this.vx += (targetX - this.vx) * blend;
      this.vz += (targetZ - this.vz) * blend;
      const oldX = this.x,
        oldZ = this.z;
      // Axis-separated capsule tests slide along a wall; substeps prevent tunnelling.
      const move = (x: number, z: number) => {
        const floor = ground.floor(x, z, this.y);
        if (
          floor === null ||
          floor > this.y + BODY.step ||
          ground.blocked(x, z, this.y, BODY.radius, BODY.height)
        )
          return false;
        this.x = x;
        this.z = z;
        if (this.grounded && floor >= this.y - 0.22) {
          this.y = floor;
          this.vy = 0;
        } else this.grounded = false;
        return true;
      };
      if (!move(this.x + this.vx * h, this.z)) {
        if (Math.abs(this.vx) > 0.1) this.collisions++;
        this.vx = 0;
      }
      if (!move(this.x, this.z + this.vz * h)) {
        if (Math.abs(this.vz) > 0.1) this.collisions++;
        this.vz = 0;
      }
      this.distance += Math.hypot(this.x - oldX, this.z - oldZ);
      if (!this.grounded) {
        this.vy -= BODY.gravity * h;
        const next = this.y + this.vy * h;
        if (
          this.vy > 0 &&
          ground.blocked(this.x, this.z, next, BODY.radius, BODY.height)
        )
          this.vy = 0;
        else this.y = next;
        const floor = ground.floor(
          this.x,
          this.z,
          this.y + Math.max(0, -this.vy * h),
        );
        if (floor !== null && this.vy <= 0 && this.y <= floor) {
          this.y = floor;
          this.vy = 0;
          this.grounded = true;
        }
      }
      if (this.speed > 0.08) {
        const wanted = Math.atan2(-this.vx, -this.vz),
          delta = Math.atan2(
            Math.sin(wanted - this.yaw),
            Math.cos(wanted - this.yaw),
          );
        this.yaw += delta * (1 - Math.exp(-18 * h));
      }
    }
  }
}
