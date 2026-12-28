import { cleanup } from "@testing-library/react";
import { afterEach, vi } from "vitest";

// jsdom has neither. The grids are checked through their tables, and by eye in the browser.
window.matchMedia = () => new EventTarget() as MediaQueryList;
HTMLCanvasElement.prototype.getContext = () => null;

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
