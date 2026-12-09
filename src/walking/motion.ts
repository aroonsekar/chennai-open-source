/** Animation distances are metres. Physics remains independently testable. */
export const GAIT = { thigh: 0.39, shin: 0.4, ankle: 0.12, hip: 0.9 } as const;
export function solveLeg(hipY: number, ankleY: number, ankleZ: number) {
  const dy = hipY - ankleY,
    raw = Math.hypot(dy, ankleZ),
    d = Math.max(0.03, Math.min(GAIT.thigh + GAIT.shin - 0.0001, raw));
  const base = Math.atan2(-ankleZ, dy),
    a = Math.acos(
      Math.max(
        -1,
        Math.min(
          1,
          (GAIT.thigh ** 2 + d * d - GAIT.shin ** 2) / (2 * GAIT.thigh * d),
        ),
      ),
    ),
    k = -Math.acos(
      Math.max(
        -1,
        Math.min(
          1,
          (d * d - GAIT.thigh ** 2 - GAIT.shin ** 2) /
            (2 * GAIT.thigh * GAIT.shin),
        ),
      ),
    );
  return {
    hip: base + a,
    knee: k,
    ankle: -base - a - k,
    reachError: Math.max(0, raw - d),
  };
}
export function gaitParameters(speed: number) {
  const run = Math.max(0, Math.min(1, (speed - 2.8) / 2.4));
  return {
    run,
    stride: 1.65 + run * 0.85,
    stance: 0.32 - run * 0.11,
    lift: 0.105 + run * 0.12,
  };
}
export function sampleFoot(phase: number, speed: number) {
  const { stride, stance, lift } = gaitParameters(speed),
    p = ((phase % 1) + 1) % 1,
    extent = stride * stance;
  if (p < stance)
    return {
      z: -extent / 2 + p * stride,
      y: GAIT.ankle,
      planted: true,
      roll: 0,
    };
  const u = (p - stance) / (1 - stance),
    s = u * u * (3 - 2 * u);
  return {
    z: extent / 2 - extent * s,
    y: GAIT.ankle + Math.sin(Math.PI * u) * lift,
    planted: false,
    roll: -Math.sin(Math.PI * u) * 0.18,
  };
}
export function selectLOD(previous: number, distance: number) {
  if (previous === 0) return distance > 14 ? (distance > 30 ? 2 : 1) : 0;
  if (previous === 1) return distance < 12 ? 0 : distance > 30 ? 2 : 1;
  return distance < 26 ? (distance < 12 ? 0 : 1) : 2;
}
