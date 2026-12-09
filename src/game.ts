export const stops = [
  { name: "Mylai Tea Kadai", x: 0, z: 0 },
  { name: "Marina Promenade", x: 48, z: 0 },
  { name: "Flower Market", x: 0, z: -48 },
  { name: "Pastel Colony", x: -48, z: 0 },
  { name: "Lighthouse Road", x: 48, z: 48 },
  { name: "Banyan Bookshop", x: 0, z: 48 },
  { name: "Music Academy", x: -48, z: -48 },
];
export type Save = { earnings: number; trips: number };
export function validateSave(raw: unknown): Save {
  const s = raw as Save;
  return s &&
    Number.isSafeInteger(s.earnings) &&
    s.earnings >= 0 &&
    s.earnings < 1e9 &&
    Number.isSafeInteger(s.trips) &&
    s.trips >= 0 &&
    s.trips < 1e7
    ? { earnings: s.earnings, trips: s.trips }
    : { earnings: 0, trips: 0 };
}
export function destination(pickup: number, random = Math.random) {
  return (
    (pickup +
      1 +
      Math.min(
        stops.length - 2,
        Math.floor(Math.max(0, random()) * (stops.length - 1)),
      )) %
    stops.length
  );
}
export class Ride {
  phase: "pickup" | "riding" = "pickup";
  pickup = 0;
  target = 0;
  fare = 0;
  save: Save;
  constructor(
    save: Save,
    private random = Math.random,
  ) {
    this.save = validateSave(save);
  }
  interact(distance: number, speed: number) {
    if (distance > 4.8 || Math.abs(speed) > 0.8) return false;
    if (this.phase === "pickup") {
      this.target = destination(this.pickup, this.random);
      const a = stops[this.pickup],
        b = stops[this.target];
      this.fare = Math.round(35 + Math.hypot(a.x - b.x, a.z - b.z) * 0.85);
      this.phase = "riding";
      return "boarded";
    }
    this.save.earnings += this.fare;
    this.save.trips++;
    this.pickup = this.target;
    this.phase = "pickup";
    return "paid";
  }
  get stop() {
    return stops[this.phase === "pickup" ? this.pickup : this.target];
  }
}
