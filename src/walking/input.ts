export class WalkInput {
  keys = new Set<string>();
  pointers = new Map<number, string>();
  stick = { x: 0, z: 0 };
  enabled = false;
  yaw = Math.PI / 4;
  zoom = 4.8;
  private stickId = -1;
  private center = [0, 0];
  private drags = new Map<number, [number, number]>();
  constructor(
    canvas: HTMLCanvasElement,
    actions: {
      jump: () => void;
      interact: () => void;
      reset: () => void;
      pause: () => void;
      blur: () => void;
    },
  ) {
    window.addEventListener("keydown", (e) => {
      if (e.target instanceof HTMLSelectElement) return;
      if (
        ["Space", "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"].includes(
          e.code,
        )
      )
        e.preventDefault();
      if (this.enabled) this.keys.add(e.code);
      if (!e.repeat) {
        if (e.code === "Escape" || e.code === "KeyP") actions.pause();
        if (this.enabled) {
          if (e.code === "Space") actions.jump();
          if (e.code === "KeyE") actions.interact();
          if (e.code === "KeyR") actions.reset();
        }
      }
    });
    window.addEventListener("keyup", (e) => this.keys.delete(e.code));
    window.addEventListener("blur", () => {
      this.clear();
      actions.blur();
    });
    document.addEventListener("visibilitychange", () => {
      this.clear();
      if (document.hidden) actions.blur();
    });
    canvas.addEventListener("pointerdown", (e) => {
      if (!this.enabled) return;
      canvas.setPointerCapture(e.pointerId);
      this.drags.set(e.pointerId, [e.clientX, e.clientY]);
      this.pointers.set(e.pointerId, "camera");
    });
    canvas.addEventListener("pointermove", (e) => {
      const old = this.drags.get(e.pointerId);
      if (old) {
        this.yaw -= (e.clientX - old[0]) * 0.006;
        this.drags.set(e.pointerId, [e.clientX, e.clientY]);
      }
    });
    const release = (e: PointerEvent) => {
      this.drags.delete(e.pointerId);
      this.pointers.delete(e.pointerId);
    };
    for (const name of ["pointerup", "pointercancel", "lostpointercapture"])
      canvas.addEventListener(name, release as EventListener);
    canvas.addEventListener(
      "wheel",
      (e) => {
        e.preventDefault();
        this.zoom = Math.max(3, Math.min(45, this.zoom + e.deltaY * 0.015));
      },
      { passive: false },
    );
    const stick = document.querySelector<HTMLElement>("#stick")!,
      knob = document.querySelector<HTMLElement>("#knob")!;
    const update = (e: PointerEvent) => {
      const dx = (e.clientX - this.center[0]) / 42,
        dz = (e.clientY - this.center[1]) / 42,
        n = Math.max(1, Math.hypot(dx, dz));
      this.stick = { x: dx / n, z: dz / n };
      knob.style.transform = `translate(${this.stick.x * 30}px,${this.stick.z * 30}px)`;
    };
    stick.addEventListener("pointerdown", (e) => {
      e.preventDefault();
      if (!this.enabled || this.stickId !== -1) return;
      const r = stick.getBoundingClientRect();
      this.center = [r.x + r.width / 2, r.y + r.height / 2];
      this.stickId = e.pointerId;
      stick.setPointerCapture(e.pointerId);
      this.pointers.set(e.pointerId, "stick");
      update(e);
    });
    stick.addEventListener("pointermove", (e) => {
      if (e.pointerId === this.stickId) update(e);
    });
    const end = (e: PointerEvent) => {
      if (e.pointerId === this.stickId) {
        this.stickId = -1;
        this.stick = { x: 0, z: 0 };
        knob.style.transform = "";
      }
      this.pointers.delete(e.pointerId);
    };
    for (const name of ["pointerup", "pointercancel", "lostpointercapture"])
      stick.addEventListener(name, end as EventListener);
    for (const button of document.querySelectorAll<HTMLButtonElement>(
      "[data-hold]",
    )) {
      button.addEventListener("pointerdown", (e) => {
        e.preventDefault();
        if (!this.enabled) return;
        button.setPointerCapture(e.pointerId);
        this.pointers.set(e.pointerId, button.dataset.hold!);
        if (button.dataset.hold === "jump") actions.jump();
      });
      for (const name of ["pointerup", "pointercancel", "lostpointercapture"])
        button.addEventListener(name, ((e: PointerEvent) => {
          this.pointers.delete(e.pointerId);
        }) as EventListener);
    }
  }
  clear() {
    this.keys.clear();
    this.pointers.clear();
    this.drags.clear();
    this.stick = { x: 0, z: 0 };
    this.stickId = -1;
    const knob = document.querySelector<HTMLElement>("#knob");
    if (knob) knob.style.transform = "";
  }
  read() {
    if (!this.enabled) return { x: 0, z: 0, sprint: false, jump: false };
    const values = [...this.pointers.values()];
    let x =
        this.stick.x +
        Number(this.keys.has("KeyD") || this.keys.has("ArrowRight")) -
        Number(this.keys.has("KeyA") || this.keys.has("ArrowLeft")),
      z =
        this.stick.z +
        Number(this.keys.has("KeyS") || this.keys.has("ArrowDown")) -
        Number(this.keys.has("KeyW") || this.keys.has("ArrowUp"));
    const n = Math.max(1, Math.hypot(x, z));
    x /= n;
    z /= n;
    return {
      x: Math.cos(this.yaw) * x + Math.sin(this.yaw) * z,
      z: -Math.sin(this.yaw) * x + Math.cos(this.yaw) * z,
      sprint:
        this.keys.has("ShiftLeft") ||
        this.keys.has("ShiftRight") ||
        values.includes("sprint"),
      jump: this.keys.has("Space") || values.includes("jump"),
    };
  }
}
