import type { Controls } from "./vehicle";
export class DrivingInput {
  keys = new Set<string>();
  pointers = new Map<number, string>();
  enabled = true;
  private buttons = document.querySelectorAll<HTMLButtonElement>("[data-key]");
  constructor(actions: {
    interact: () => void;
    reset: () => void;
    pause: () => void;
    blur: () => void;
  }) {
    const map: Record<string, string> = {
      KeyW: "forward",
      ArrowUp: "forward",
      KeyS: "back",
      ArrowDown: "back",
      KeyA: "left",
      ArrowLeft: "left",
      KeyD: "right",
      ArrowRight: "right",
      Space: "brake",
    };
    window.addEventListener("keydown", (e) => {
      if (e.target instanceof HTMLSelectElement) return;
      if (map[e.code]) {
        e.preventDefault();
        if (this.enabled) this.keys.add(map[e.code]);
      }
      if (!e.repeat) {
        if (e.code === "KeyP" || e.code === "Escape") actions.pause();
        if (this.enabled) {
          if (e.code === "KeyE") actions.interact();
          if (e.code === "KeyR") actions.reset();
        }
      }
    });
    window.addEventListener("keyup", (e) => this.keys.delete(map[e.code]));
    window.addEventListener("blur", () => {
      this.clear();
      actions.blur();
    });
    document.addEventListener("visibilitychange", () => {
      this.clear();
      if (document.hidden) actions.blur();
    });
    for (const button of this.buttons) {
      button.addEventListener("pointerdown", (e) => {
        e.preventDefault();
        if (!this.enabled) return;
        button.setPointerCapture(e.pointerId);
        this.pointers.set(e.pointerId, button.dataset.key!);
        this.paint();
      });
      const release = (e: PointerEvent) => {
        this.pointers.delete(e.pointerId);
        this.paint();
      };
      button.addEventListener("pointerup", release);
      button.addEventListener("pointercancel", release);
      button.addEventListener("lostpointercapture", release);
    }
  }
  clear() {
    this.keys.clear();
    this.pointers.clear();
    this.paint();
  }
  private paint() {
    for (const button of this.buttons)
      button.classList.toggle(
        "held",
        [...this.pointers.values()].includes(button.dataset.key!),
      );
  }
  active(k: string) {
    if (this.keys.has(k)) return true;
    for (const value of this.pointers.values()) if (value === k) return true;
    return false;
  }
  read(out: Controls) {
    for (const k of ["forward", "back", "left", "right", "brake"] as const)
      out[k] = this.active(k);
    return out;
  }
}
