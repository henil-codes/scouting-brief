import { useSyncExternalStore } from "react";

export interface Selection {
  readonly team: string | null;
  readonly map: string | null;
}

export function parseSelection(hash: string): Selection {
  const params = new URLSearchParams(hash.replace(/^#/, ""));
  return { team: params.get("team"), map: params.get("map") };
}

export function selectionHash(team: string, map: string | null): string {
  return `#${new URLSearchParams(map === null ? { team } : { team, map })}`;
}

function subscribe(onChange: () => void) {
  window.addEventListener("hashchange", onChange);
  return () => window.removeEventListener("hashchange", onChange);
}

/** The choice lives in the address, so reload, the back button and shared links work. */
export function useSelection(): Selection {
  return parseSelection(useSyncExternalStore(subscribe, () => window.location.hash));
}

export function select(team: string, map: string | null) {
  window.location.hash = selectionHash(team, map);
}
