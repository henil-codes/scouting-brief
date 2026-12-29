import { useSyncExternalStore } from "react";

/** "cards" is the default, so it is left out of the address. */
export type View = "cards" | "brief" | "proof" | "guide";

export interface Selection {
  readonly team: string | null;
  readonly map: string | null;
  readonly view: View;
}

const VIEWS: readonly View[] = ["cards", "brief", "proof", "guide"];

export function parseSelection(hash: string): Selection {
  const params = new URLSearchParams(hash.replace(/^#/, ""));
  return { team: params.get("team"), map: params.get("map"), view: VIEWS.find((v) => v === params.get("view")) ?? "cards" };
}

export function selectionHash({ team, map, view }: Selection): string {
  const params = new URLSearchParams();
  if (team !== null) params.set("team", team);
  if (map !== null) params.set("map", map);
  if (view !== "cards") params.set("view", view);
  return `#${params}`;
}

function subscribe(onChange: () => void) {
  window.addEventListener("hashchange", onChange);
  return () => window.removeEventListener("hashchange", onChange);
}

/** The choice lives in the address, so reload, the back button and shared links work. */
export function useSelection(): Selection {
  return parseSelection(useSyncExternalStore(subscribe, () => window.location.hash));
}

export function select(selection: Selection) {
  window.location.hash = selectionHash(selection);
}
