export interface Controls {
  forward: boolean;
  back: boolean;
  left: boolean;
  right: boolean;
  brake: boolean;
}
export interface Ground {
  height(x: number, z: number, near: number): number | null;
  blocked(x: number, z: number, y: number): boolean;
}
export class Vehicle {
  x: number;
  z: number;
  y = 0;
  speed = 0;
  yaw: number;
  steer = 0;
  distance = 0;
  collisions = 0;
  constructor(spawn: { x: number; z: number; yaw: number }) {
    this.x = spawn.x;
    this.z = spawn.z;
    this.yaw = spawn.yaw;
  }
  step(dt: number, input: Controls, ground: Ground) {
    if (dt <= 0) return;
    dt = Math.min(dt, 0.05);
    const n = Math.ceil(dt / (1 / 120)),
      h = dt / n;
    for (let i = 0; i < n; i++) {
      const throttle = Number(input.forward) - Number(input.back);
      this.steer +=
        (Number(input.left) - Number(input.right) - this.steer) *
        (1 - Math.exp(-9 * h));
      if (input.brake) this.speed *= Math.exp(-12 * h);
      else if (throttle) this.speed += throttle * 5 * h;
      else this.speed *= Math.exp(-1.5 * h);
      this.speed = Math.max(-4, Math.min(14, this.speed));
      if (Math.abs(this.speed) < 0.025) this.speed = 0;
      const yaw =
          this.yaw + (this.speed / 2.05) * Math.tan(this.steer * 0.78) * h,
        nx = this.x - Math.sin(yaw) * this.speed * h,
        nz = this.z - Math.cos(yaw) * this.speed * h;
      const y = ground.height(nx, nz, this.y);
      let valid = y !== null && Math.abs(y - this.y) < 0.65;
      if (valid)
        for (const along of [-1, 0, 1]) {
          const cx = nx - Math.sin(yaw) * along,
            cz = nz - Math.cos(yaw) * along;
          if (ground.blocked(cx, cz, y!)) {
            valid = false;
            break;
          }
          for (const side of [-0.85, 0.85]) {
            const xx = cx + Math.cos(yaw) * side,
              zz = cz - Math.sin(yaw) * side,
              hh = ground.height(xx, zz, y!);
            if (hh === null || Math.abs(hh - y!) > 0.5) {
              valid = false;
              break;
            }
          }
          if (!valid) break;
        }
      if (valid) {
        this.distance += Math.hypot(nx - this.x, nz - this.z);
        this.x = nx;
        this.z = nz;
        this.y = y!;
        this.yaw = yaw;
      } else {
        if (Math.abs(this.speed) > 0.1) this.collisions++;
        this.speed = 0;
      }
    }
  }
}
