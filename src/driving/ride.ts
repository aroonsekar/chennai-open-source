import { validateSave, type Save } from "../game";
import { Network, type Route } from "./network";
export class ChennaiRide {
  phase: "pickup" | "riding" | "paid" = "pickup";
  pickup = 0;
  target = 0;
  fare = 0;
  route: Route | null = null;
  cooldown = 0;
  save: Save;
  private intro = true;
  constructor(
    readonly network: Network,
    save: unknown,
    private random = Math.random,
  ) {
    this.save = validateSave(save);
    this.pickup = network.data.intro[0];
    this.target = this.pickup;
  }
  get stop() {
    return this.network.data.stops[this.target];
  }
  navigate(x: number, z: number, height = 0.12) {
    this.route = this.network.route(x, z, this.stop.node, height);
    return this.route;
  }
  interact(x: number, z: number, speed: number, height = 0.12) {
    if (
      this.phase === "paid" ||
      ![x, z, speed, height].every(Number.isFinite) ||
      Math.abs(height - (this.stop.height ?? 0.12)) > 1 ||
      Math.hypot(x - this.stop.xy[0], z - this.stop.xy[1]) > 5 ||
      Math.abs(speed) > 0.65
    )
      return false;
    if (this.phase === "pickup") {
      const candidates = this.intro
        ? [this.network.data.intro[1]]
        : this.network.data.stops
            .map((s, i) => ({ i, d: Math.hypot(s.xy[0] - x, s.xy[1] - z) }))
            .filter((s) => s.i !== this.pickup && s.d >= 70 && s.d < 1100)
            .sort((a, b) => a.d - b.d)
            .slice(0, 12)
            .map((s) => s.i);
      const offset = Math.min(
        candidates.length - 1,
        Math.floor(
          Math.max(0, Math.min(0.999999, this.random())) * candidates.length,
        ),
      );
      for (let i = 0; i < candidates.length; i++) {
        const target = candidates[(offset + i) % candidates.length],
          route = this.network.route(
            x,
            z,
            this.network.data.stops[target].node,
            height,
          );
        if (!route || route.length > 2200) continue;
        this.target = target;
        this.route = route;
        this.fare = Math.round(35 + route.length * 0.1);
        this.phase = "riding";
        this.intro = false;
        return "boarded" as const;
      }
      return false;
    }
    this.save = validateSave({
      earnings: Math.min(999999999, this.save.earnings + this.fare),
      trips: Math.min(9999999, this.save.trips + 1),
    });
    this.phase = "paid";
    this.cooldown = 1.8;
    return "paid" as const;
  }
  update(dt: number) {
    if (this.phase === "paid") {
      this.cooldown -= dt;
      if (this.cooldown <= 0) {
        this.phase = "pickup";
        this.pickup = this.target;
        return true;
      }
    }
    return false;
  }
}
